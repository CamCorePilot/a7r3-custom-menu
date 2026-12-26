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
    secs.append(dict(name=f[0], typ=f[1], addr=f[3], off=f[4], size=f[5]))
sh = secs[si]


def sname(n):
    e = b.index(b'\0', sh['off'] + n)
    return b[sh['off'] + n:e].decode()


for s in secs:
    s['nm'] = sname(s['name'])
by = {s['nm']: s for s in secs}
text = by['.text']
data = b[text['off']:text['off'] + text['size']]
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
T = 0x8305bc
callers = []
addr = text['addr']
end = addr + text['size']
while addr < end:
    chunk = data[addr - text['addr']:addr - text['addr'] + 16]
    ins = next(md.disasm(chunk, addr), None)
    if ins is None:
        addr += 2
        continue
    addr += ins.size
    if ins.mnemonic in ('bl', 'b.w') and '#' in ins.op_str:
        try:
            t = int(ins.op_str.split('#')[1], 16)
        except (IndexError, ValueError):
            continue
        if t == T:
            callers.append(ins.address)
print('callers of input dispatch:', [hex(c) for c in callers][:12])
