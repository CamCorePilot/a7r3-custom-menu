"""Follow pointer chains backwards from a data address to find code that uses it."""
import struct
import sys

from capstone import *

P = r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\viewUnified2.so'
START = 0xa381f4
b = open(P, 'rb').read()
e_shoff, = struct.unpack_from('<I', b, 0x20)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x2e)
secs = []
for i in range(e_shnum):
    o = e_shoff + i * e_shentsize
    name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIIIIIIIII', b, o)
    secs.append(dict(name=name, typ=typ, addr=addr, off=off, size=size))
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


# index all relative relocations: addend -> [r_offset]
r = by['.rel.dyn']
n = r['size'] // 8
by_addend = {}
for i in range(n):
    off, info = struct.unpack_from('<II', b, r['off'] + i * 8)
    if (info & 0xff) != 23 or off + 4 > len(b):
        continue
    add = struct.unpack_from('<I', b, off)[0]
    by_addend.setdefault(add, []).append(off)

# index code literal loads
text = by['.text']
md = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
lit_loaders = {}
for ins in md.disasm(b[text['off']:text['off'] + text['size']], text['addr']):
    if ins.mnemonic != 'ldr' or 'pc' not in ins.op_str:
        continue
    try:
        imm = int(ins.op_str.split('#')[-1].rstrip(']'), 0)
    except ValueError:
        continue
    lit_loaders.setdefault(ins.address + 8 + imm, []).append(ins.address)

print('indexed', len(by_addend), 'addends,', len(lit_loaders), 'literal targets')

frontier = [(START, [])]
seen = set()
for depth in range(5):
    nxt = []
    for addr, path in frontier:
        if addr in seen:
            continue
        seen.add(addr)
        refs = by_addend.get(addr, [])
        code = lit_loaders.get(addr, [])
        if refs or code:
            print('%.0f d  %#x  sector=%s  code_loaders=%s  pointer_refs=%s' %
                  (depth, addr, sec_of(addr), [hex(c) for c in code[:4]], [hex(x) for x in refs[:6]]))
        for o in refs:
            if sec_of(o) in ('.rodata', '.data'):
                nxt.append((o, path + [addr]))
    frontier = nxt
