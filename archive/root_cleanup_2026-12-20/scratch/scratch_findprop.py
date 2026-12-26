"""Find references to a data address in libObj.so via relative relocations and literal pools."""
import struct
import sys

P = sys.argv[1] if len(sys.argv) > 1 else r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\libObj.so'
TARGET = int(sys.argv[2], 16) if len(sys.argv) > 2 else 0xa3821c

b = open(P, 'rb').read()
print('size', len(b), 'magic', b[:4])
e_shoff, = struct.unpack_from('<I', b, 0x20)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x2e)
e_type, e_machine = struct.unpack_from('<HH', b, 0x10)
print('type', e_type, 'machine', e_machine, 'shoff', hex(e_shoff), 'shnum', e_shnum)
secs = []
for i in range(e_shnum):
    o = e_shoff + i * e_shentsize
    name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIIIIIIIII', b, o)
    secs.append(dict(name=name, typ=typ, addr=addr, off=off, size=size, link=link, entsize=entsize))
sh = secs[e_shstrndx]


def sname(n):
    e = b.index(b'\0', sh['off'] + n)
    return b[sh['off'] + n:e].decode()


for s in secs:
    s['nm'] = sname(s['name'])
by = {s['nm']: s for s in secs}
print('sections', [(s['nm'], hex(s['addr']), s['size']) for s in secs if s['nm'] in ('.text', '.rodata', '.data', '.rel.dyn', '.rel.plt', '.dynamic')])

hits = []
for rn in ('.rel.dyn', '.rel.plt'):
    if rn not in by:
        continue
    r = by[rn]
    n = r['size'] // 8
    for i in range(n):
        off, info = struct.unpack_from('<II', b, r['off'] + i * 8)
        typ = info & 0xff
        add = struct.unpack_from('<I', b, off)[0] if off + 4 <= len(b) else 0
        if typ == 23 and add == TARGET:  # R_ARM_RELATIVE
            hits.append((rn, off, add))
        elif add == TARGET:
            hits.append((rn, off, add, 'type%d' % typ))
print('reloc hits for', hex(TARGET), hits[:20])

# also raw word search (in case of non-relocated constant in data)
w = struct.pack('<I', TARGET)
pos = [i for i in range(0, len(b) - 4, 4) if b[i:i + 4] == w]
print('raw word hits', len(pos), [hex(p) for p in pos[:10]])
