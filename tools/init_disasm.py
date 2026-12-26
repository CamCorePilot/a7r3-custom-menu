"""Dump annotated Thumb-2 disassembly of initrd sbin/init with symbol + string resolution."""
import struct, sys
from capstone import *

P = r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha3_unpacked\initrd.img_unpacked\sbin\init'
b = open(P, 'rb').read()

e_shoff, = struct.unpack_from('<I', b, 0x20)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x2e)
secs = []
for i in range(e_shnum):
    off = e_shoff + i * e_shentsize
    name, typ, flags, addr, offset, size, link, info, align, entsize = struct.unpack_from('<IIIIIIIIII', b, off)
    secs.append(dict(name=name, typ=typ, addr=addr, off=offset, size=size, link=link, entsize=entsize))
shstr = secs[e_shstrndx]
def sname(n):
    e = b.index(b'\0', shstr['off'] + n)
    return b[shstr['off'] + n:e].decode()
for s in secs:
    s['nm'] = sname(s['name'])
byoff = {s['nm']: s for s in secs}

def syms(secname):
    s = byoff[secname]
    strtab = secs[s['link']]['off']
    out = []
    for i in range(s['size'] // 16):
        o = s['off'] + i * 16
        nm, val, size, info, other, shndx = struct.unpack_from('<IIIBBH', b, o)
        e = b.index(b'\0', strtab + nm)
        out.append(dict(name=b[strtab + nm:e].decode(), val=val, size=size, info=info))
    return out

allsyms = {}
symsize = {}
for sn in ('.symtab', '.dynsym'):
    if sn not in byoff:
        continue
    for x in syms(sn):
        if x['val'] and (x['info'] & 0xf) == 2:
            a = x['val'] & ~1
            allsyms.setdefault(a, x['name'])
            if x['size']:
                symsize[a] = x['size']

text = byoff['.text']
data = b[text['off']:text['off'] + text['size']]
base = text['addr']

md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
md.detail = False
insns = list(md.disasm(data, base))
addr2i = {i.address: k for k, i in enumerate(insns)}

def rdstr(addr):
    for s in secs:
        if s['typ'] != 8 and s['addr'] and s['addr'] <= addr < s['addr'] + s['size']:
            o = s['off'] + (addr - s['addr'])
            e = b.find(b'\0', o)
            if e < 0 or e - o > 200:
                return None
            try:
                return b[o:e].decode()
            except UnicodeDecodeError:
                return None
    return None

def ptrval(addr):
    for s in secs:
        if s['typ'] != 8 and s['addr'] and s['addr'] <= addr < s['addr'] + s['size']:
            o = s['off'] + (addr - s['addr'])
            return struct.unpack_from('<I', b, o)[0]
    return None

def ann_of(ins):
    if ins.mnemonic in ('bl', 'blx', 'b', 'b.w', 'beq', 'bne', 'cbz', 'cbnz', 'bx', 'bcc', 'bhs', 'blo') and ins.op_str.startswith('#'):
        try:
            tgt = int(ins.op_str[1:].replace('.w', ''), 16) & ~1
        except ValueError:
            return ''
        n = allsyms.get(tgt)
        return f'  ; <{n}>' if n else ''
    if ins.mnemonic == 'ldr' and '[pc, ' in ins.op_str:
        import re
        m = re.search(r'#(-?0x[0-9a-f]+)', ins.op_str)
        if not m:
            return ''
        off = int(m.group(1), 16)
        lit = ((ins.address + 4) & ~3) + off
        r = rdstr(lit)
        if r:
            return f'  ; "{r}"'
        v = ptrval(lit)
        if v is not None:
            r2 = rdstr(v)
            n = allsyms.get(v & ~1)
            tag = f'"{r2}"' if r2 else (n or '')
            return f'  ; [lit {lit:#x}]={v:#x} {("<" + tag + ">") if tag else ""}'
        return f'  ; lit@{lit:#x}'
    return ''

def dump(func, limit=None):
    starts = [v for v, n in allsyms.items() if n == func] if isinstance(func, str) else [func]
    if not starts:
        print(f'!! no symbol {func}')
        return
    for st in starts:
        st &= ~1
        print(f'\n=== {func if isinstance(func,str) else hex(func)} @ {st:#x} size={symsize.get(st)}')
        k = addr2i.get(st)
        if k is None:
            print('  not in .text'); continue
        end = st + (symsize.get(st) or 0x600)
        n = 0
        for ins in insns[k:]:
            if ins.address >= end and ins.address != st:
                break
            print(f'  {ins.address:06x} {ins.bytes.hex():8s} {ins.mnemonic:8s} {ins.op_str}{ann_of(ins)}')
            n += 1
            if limit and n > limit:
                print('  ...'); break

if __name__ == '__main__':
    for f in sys.argv[1:] or ['main']:
        dump(f)
