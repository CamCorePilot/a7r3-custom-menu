"""Check whether stock view factories are exported and who imports them."""
import struct
import sys

LIBS = [
    r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\viewUnified2.so',
    r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\libObj.so',
    r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\bin\im.elf',
]
WANT = ('ViewSettingMenuToInstance', 'ViewSinglePbToInstance', 'ViewFnMenuToInstance')


def syms(path):
    b = open(path, 'rb').read()
    e_shoff, = struct.unpack_from('<I', b, 0x20)
    es, en, si = struct.unpack_from('<HHH', b, 0x2e)
    secs = []
    for i in range(en):
        o = e_shoff + i * es
        f = struct.unpack_from('<IIIIIIIIII', b, o)
        secs.append(dict(name=f[0], typ=f[1], addr=f[3], off=f[4], size=f[5], link=f[6], entsize=f[9]))
    sh = secs[si]

    def sname(n):
        e = b.index(b'\0', sh['off'] + n)
        return b[sh['off'] + n:e].decode()

    for s in secs:
        s['nm'] = sname(s['name'])
    by = {s['nm']: s for s in secs}
    out = {}
    for sn in ('.dynsym', '.symtab'):
        if sn not in by:
            continue
        s = by[sn]
        strtab = secs[s['link']]['off']
        for i in range(s['size'] // 16):
            o = s['off'] + i * 16
            nm, val, size, info, other, shndx = struct.unpack_from('<IIIBBH', b, o)
            e = b.index(b'\0', strtab + nm)
            name = b[strtab + nm:e].decode()
            if name in WANT:
                out.setdefault(name, []).append((sn, val, size, info & 0xf, shndx))
    return out


for p in LIBS:
    print('===', p.split('\\')[-1])
    got = syms(p)
    for name, hits in sorted(got.items()):
        for sn, val, size, typ, shndx in hits:
            print('  %-28s %-8s val=%#x size=%d type=%d shndx=%d' % (name, sn, val, size, typ, shndx))
    if not got:
        print('  (none)')
