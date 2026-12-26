import struct

P = r'build\ownercheck\liba7r_startup_full_v14.so'
b = open(P, 'rb').read()
assert b[:4] == b'\x7fELF', 'not ELF'
e_shoff, = struct.unpack_from('<I', b, 0x20)
e_shentsize, e_shnum, e_shstrndx = struct.unpack_from('<HHH', b, 0x2e)
secs = []
for i in range(e_shnum):
    o = e_shoff + i * e_shentsize
    name, typ, flags, addr, off, size, link, info, align, entsize = struct.unpack_from('<IIIIIIIIII', b, o)
    secs.append(dict(name=name, typ=typ, addr=addr, off=off, size=size, link=link, entsize=entsize))
shstr = secs[e_shstrndx]


def sname(off):
    e = b.index(b'\0', shstr['off'] + off)
    return b[shstr['off'] + off:e].decode()


for s in secs:
    s['nm'] = sname(s['name'])
byname = {s['nm']: s for s in secs}
dynsym = byname.get('.dynsym')
dynstr = byname.get('.dynstr')
assert dynsym and dynstr, [s['nm'] for s in secs]
n = dynsym['size'] // 16
want = ('A7R_Lifecycle_Report', 'A7R_Touch', 'A7R_Lifecycle')
found = {}
for i in range(1, n):
    o = dynsym['off'] + i * 16
    nameoff, value, size, info, other, shndx = struct.unpack_from('<IIIIHH', b, o)
    e = b.index(b'\0', dynstr['off'] + nameoff)
    nm = b[dynstr['off'] + nameoff:e].decode('latin1')
    for w in want:
        if nm.startswith(w):
            found[nm] = value
for k, v in sorted(found.items()):
    print('%-40s offset %#x' % (k, v))
