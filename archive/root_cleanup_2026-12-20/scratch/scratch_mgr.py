import struct
from capstone import *

P = r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\libObj.so'
b = open(P, 'rb').read()
e_shoff, = struct.unpack_from('<I', b, 0x20)
es, en, si = struct.unpack_from('<HHH', b, 0x2e)
secs = []
for i in range(en):
    o = e_shoff + i * es
    f = struct.unpack_from('<IIIIIIIIII', b, o)
    secs.append(dict(addr=f[3], off=f[4], size=f[5]))
txt = [s for s in secs if s['addr'] <= 0x832a44 < s['addr'] + s['size']][0]
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)

# find the nearest prologue before the dispatch call
cands = []
addr = 0x832800
while addr < 0x832a44:
    off = txt['off'] + (addr - txt['addr'])
    ins = next(md.disasm(b[off:off + 4], addr), None)
    if ins is None:
        addr += 2
        continue
    if ins.mnemonic.startswith('push') and 'lr' in ins.op_str:
        cands.append(addr)
    addr += ins.size
print('prologues:', [hex(c) for c in cands])
start = cands[-1]
off = txt['off'] + (start - txt['addr'])
print('---- from', hex(start))
for ins in md.disasm(b[off:off + 0x260], start):
    print('  %08x %s %s' % (ins.address, ins.mnemonic, ins.op_str))
