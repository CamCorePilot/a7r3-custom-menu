import struct
import sys

P = r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\viewUnified2.so'
b = open(P, 'rb').read()
e_shoff, = struct.unpack_from('<I', b, 0x20)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x2e)
secs = []
for i in range(e_shnum):
    o = e_shoff + i * e_shentsize
    name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIIIIIIIII', b, o)
    secs.append(dict(name=name, typ=typ, addr=addr, off=off, size=size, link=link))
sh = secs[e_shstrndx]


def sname(n):
    e = b.index(b'\0', sh['off'] + n)
    return b[sh['off'] + n:e].decode()


for s in secs:
    s['nm'] = sname(s['name'])
by = {s['nm']: s for s in secs}


def at(vaddr, n=64):
    for s in secs:
        if s['typ'] != 8 and s['addr'] and s['addr'] <= vaddr < s['addr'] + s['size']:
            o = s['off'] + (vaddr - s['addr'])
            return b[o:o + n], s['nm'], o
    return None, None, None


raw, sec, off = at(0x62de38, 64)
print('at 0x62de38:', sec, hex(off) if off else None, raw)
for v in (0xa381f4, 0xa3821c, 0xa6cd34, 0xa3cdbc, 0xa2d32c):
    raw, sec, off = at(v, 16)
    print(hex(v), sec, hex(off) if off else None, raw.hex() if raw else None)

# relocations with r_offset in the property struct range
r = by['.rel.dyn']
n = r['size'] // 8
inside = []
for i in range(n):
    o_off, info = struct.unpack_from('<II', b, r['off'] + i * 8)
    if 0xa381f4 <= o_off < 0xa38230:
        inside.append((hex(o_off), 'type%d' % (info & 0xff), hex(struct.unpack_from('<I', b, o_off)[0] if o_off + 4 <= len(b) else 0)))
print('relocs in property struct:', inside)
# relocations whose target word currently holds a pointer
raw, sec, off = at(0xa381f4, 48)
print('property words', [hex(x) for x in struct.unpack_from('<12I', b, off)])
