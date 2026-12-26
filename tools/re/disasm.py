"""Disassemble one function of an ARM32 .so from the firmware tree, resolving PLT calls to imported symbol names.

  .venv\\Scripts\\python.exe tools\\re\\disasm.py FILE SYMBOL_SUBSTRING [MAX_INSNS]

FILE is a path or a bare name looked up in the unpacked A7R III lib folder. SYMBOL_SUBSTRING is matched against the mangled dynsym names
(first match wins; use the full mangled name to be exact). Thumb functions are detected from the symbol's bit 0.
"""
import os
import struct
import sys

from capstone import CS_ARCH_ARM, CS_MODE_ARM, CS_MODE_THUMB, Cs

LIB = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'unpacked', 'firmware.tar_unpacked', '0700_part_image', 'dev',
                   'nflasha15_unpacked', 'lib')


def load(path):
    b = open(path, 'rb').read()
    shoff = struct.unpack_from('<I', b, 0x20)[0]
    shentsize, shnum = struct.unpack_from('<HH', b, 0x2e)
    secs = [struct.unpack_from('<10I', b, shoff + i * shentsize) for i in range(shnum)]
    phoff = struct.unpack_from('<I', b, 0x1c)[0]
    phentsize, phnum = struct.unpack_from('<HH', b, 0x2a)
    segs = [struct.unpack_from('<8I', b, phoff + i * phentsize) for i in range(phnum)]
    return b, secs, segs


def va2off(segs, va):
    for t, off, pva, pa, fsz, msz, fl, al in segs:
        if t == 1 and pva <= va < pva + fsz:
            return off + va - pva
    return None


def cstr(b, o):
    return b[o:b.index(b'\0', o)].decode('latin1')


def main():
    path = sys.argv[1] if os.path.exists(sys.argv[1]) else os.path.join(LIB, sys.argv[1])
    want = sys.argv[2]
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 400
    b, secs, segs = load(path)
    dynsym = next(s for s in secs if s[1] == 11)
    dynstr = secs[dynsym[6]]
    syms = {}
    byaddr = {}
    for i in range(dynsym[5] // 16):
        nm, val, sz, info, other, shndx = struct.unpack_from('<IIIBBH', b, dynsym[4] + i * 16)
        name = cstr(b, dynstr[4] + nm)
        syms[i] = name
        if val:
            byaddr.setdefault(val & ~1, name)
    # PLT: map stub address -> imported name through the GOT slot it jumps through
    got2name = {}
    for s in secs:
        if s[1] == 9:   # SHT_REL
            for j in range(s[5] // 8):
                r_off, r_info = struct.unpack_from('<II', b, s[4] + j * 8)
                if (r_info & 0xff) in (22, 21):   # JUMP_SLOT / GLOB_DAT
                    got2name[r_off] = syms.get(r_info >> 8, '?')
    plt = {}
    md_arm = Cs(CS_ARCH_ARM, CS_MODE_ARM)
    md_arm.detail = False
    for s in secs:
        # the PLT section is executable PROGBITS with 20-byte header then 12-byte stubs; find it by flags (alloc+exec) and name-less heuristic
        if s[1] == 1 and (s[2] & 4) and s[5] and s[5] < 0x40000:
            for a in range(s[3] + 20, s[3] + s[5], 12):
                o = va2off(segs, a)
                if o is None:
                    break
                ins = list(md_arm.disasm(b[o:o + 12], a))
                if len(ins) == 3 and ins[0].mnemonic == 'add' and ins[2].mnemonic == 'ldr' and 'pc' in ins[2].op_str:
                    try:
                        imm1 = int(ins[0].op_str.split('#')[-1], 0)
                        imm2 = int(ins[1].op_str.split('#')[-1], 0)
                        imm3 = int(ins[2].op_str.split('#')[-1].split(']')[0], 0)
                    except ValueError:
                        continue
                    got = a + 8 + imm1 + imm2 + imm3
                    if got in got2name:
                        plt[a] = got2name[got]
    target = next((n for n in syms.values() if n == want), None) or next((n for n in syms.values() if want in n), None)   # exact name wins
    if not target:
        sys.exit('no symbol matches ' + want)
    i = next(k for k, v in syms.items() if v == target)
    nm, val, sz, info, other, shndx = struct.unpack_from('<IIIBBH', b, dynsym[4] + i * 16)
    thumb = val & 1
    a = val & ~1
    o = va2off(segs, a)
    print('%s\n  vaddr=%#x size=%d %s  (plt stubs resolved: %d)' % (target, a, sz, 'thumb' if thumb else 'arm', len(plt)))
    md = Cs(CS_ARCH_ARM, CS_MODE_THUMB if thumb else CS_MODE_ARM)
    n = 0
    for ins in md.disasm(b[o:o + (sz or 400)], a):
        note = ''
        if ins.mnemonic in ('bl', 'blx', 'b', 'b.w') and ins.op_str.startswith('#'):
            t = int(ins.op_str[1:], 16)
            note = '   ; ' + (plt.get(t) or byaddr.get(t) or 'sub_%x' % t)
        print('  %06x  %-8s %s%s' % (ins.address, ins.mnemonic, ins.op_str, note))
        n += 1
        if n >= limit:
            break


if __name__ == '__main__':
    main()
