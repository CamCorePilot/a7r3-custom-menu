"""Find code that loads a specific literal-pool address in an ARM shared library."""
import struct
import sys
from capstone import *

P, TARGET = sys.argv[1], int(sys.argv[2], 16)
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
text = by['.text']
data = b[text['off']:text['off'] + text['size']]
md = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
hits = []
for ins in md.disasm(data, text['addr']):
    if ins.mnemonic != 'ldr' or 'pc' not in ins.op_str:
        continue
    try:
        imm = int(ins.op_str.split('#')[-1].rstrip(']'), 0)
    except ValueError:
        continue
    lit = ins.address + 8 + imm
    if lit == TARGET:
        hits.append((ins.address, ins.mnemonic, ins.op_str))
print('code hits loading lit', hex(TARGET), len(hits))
for a, m, o in hits[:10]:
    print(hex(a), m, o)

# disassemble context around each hit
if hits:
    start = hits[0][0] - 0x120
    md2 = Cs(CS_ARCH_ARM, CS_MODE_ARM | CS_MODE_LITTLE_ENDIAN)
    off = text['off'] + (start - text['addr'])
    print('--- context from', hex(start))
    for ins in md2.disasm(b[off:off + 0x1c0], start):
        print('  %08x %s %s' % (ins.address, ins.mnemonic, ins.op_str))
