"""Follow pointer chains backwards from a data address to the Thumb code that uses it."""
import struct

from capstone import *

P = r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\viewUnified2.so'
START = int(__import__('sys').argv[1], 16) if len(__import__('sys').argv) > 1 else 0xa381f4
b = open(P, 'rb').read()
e_shoff, = struct.unpack_from('<I', b, 0x20)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x2e)
secs = []
for i in range(e_shnum):
    o = e_shoff + i * e_shentsize
    f = struct.unpack_from('<IIIIIIIIII', b, o)
    secs.append(dict(name=f[0], typ=f[1], addr=f[3], off=f[4], size=f[5], entsize=f[9]))
sh = secs[e_shstrndx]


def sname(n):
    e = b.index(b'\0', sh['off'] + n)
    return b[sh['off'] + n:e].decode()


for s in secs:
    s['nm'] = sname(s['name'])
by = {s['nm']: s for s in secs}


def sec_of(v):
    for s in secs:
        if s['typ'] != 8 and s['addr'] and s['addr'] <= v < s['addr'] + s['size']:
            return s['nm']
    return None


r = by['.rel.dyn']
n = r['size'] // 8
by_addend = {}
for i in range(n):
    off, info = struct.unpack_from('<II', b, r['off'] + i * 8)
    if (info & 0xff) != 23 or off + 4 > len(b):
        continue
    add = struct.unpack_from('<I', b, off)[0]
    by_addend.setdefault(add, []).append(off)

text = by['.text']
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
lit = {}
count = 0
data = b[text['off']:text['off'] + text['size']]
addr = text['addr']
end = text['addr'] + text['size']
while addr < end:
    chunk = data[addr - text['addr']: addr - text['addr'] + 16]
    ins = next(md.disasm(chunk, addr), None)
    if ins is None:
        addr += 2
        continue
    count += 1
    addr += ins.size
    if ins.mnemonic != 'ldr' or 'pc' not in ins.op_str or '#' not in ins.op_str:
        continue
    try:
        imm = int(ins.op_str.split('#')[-1].rstrip(']'), 0)
    except ValueError:
        continue
    lit.setdefault(((ins.address + 4) & ~3) + imm, []).append(ins.address)
print('disassembled', count, 'thumb instructions,', len(lit), 'literal targets')

frontier = [(START, 0)]
seen = set()
for depth in range(6):
    nxt = []
    for addr, _ in frontier:
        if addr in seen:
            continue
        seen.add(addr)
        code = lit.get(addr, [])
        refs = by_addend.get(addr, [])
        if code or refs:
            print('depth %d  %#x (%s) code=%s refs=%s' %
                  (depth, addr, sec_of(addr), [hex(c) for c in code[:5]], [hex(x) for x in refs[:5]]))
        for o in refs:
            if sec_of(o) in ('.rodata', '.data'):
                nxt.append((o, depth))
    frontier = nxt
