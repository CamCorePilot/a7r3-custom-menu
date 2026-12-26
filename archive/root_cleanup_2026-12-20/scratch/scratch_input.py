import struct
import sys

from capstone import *

P = r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\libObj.so'
TARGET = 0x8305bd
b = open(P, 'rb').read()
e_shoff, = struct.unpack_from('<I', b, 0x20)
es, en, si = struct.unpack_from('<HHH', b, 0x2e)
secs = []
for i in range(en):
    o = e_shoff + i * es
    f = struct.unpack_from('<IIIIIIIIII', b, o)
    secs.append(dict(name=f[0], typ=f[1], addr=f[3], off=f[4], size=f[5]))
sh = secs[si]


def sname(n):
    e = b.index(b'\0', sh['off'] + n)
    return b[sh['off'] + n:e].decode()


for s in secs:
    s['nm'] = sname(s['name'])
by = {s['nm']: s for s in secs}
text = by['.text']


def v2o(v):
    for s in secs:
        if s['typ'] != 8 and s['addr'] and s['addr'] <= v < s['addr'] + s['size']:
            return s['off'] + (v - s['addr']), s['nm']
    return None, None


# who points at it?
r = by['.rel.dyn']
n = r['size'] // 8
refs = []
for i in range(n):
    off, info = struct.unpack_from('<II', b, r['off'] + i * 8)
    if (info & 0xff) == 23 and off + 4 <= len(b):
        if struct.unpack_from('<I', b, off)[0] == TARGET:
            refs.append(off)
print('pointers to %#x: %s (sections %s)' % (TARGET, [hex(x) for x in refs], [v2o(x)[1] for x in refs]))

# disassemble the function prologue (thumb)
off, sec = v2o(TARGET)
print('at', sec, hex(off))
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
code = b[off:off + 200]
for ins in md.disasm(code, TARGET):
    print('  %08x %s %s' % (ins.address, ins.mnemonic, ins.op_str))
    if ins.address > TARGET + 0x60:
        break
