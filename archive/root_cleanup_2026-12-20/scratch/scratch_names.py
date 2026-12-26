import re
import struct
import sys

for P in (r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\viewUnified2.so',):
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

    def v2o(v):
        for s in secs:
            if s['typ'] != 8 and s['addr'] and s['addr'] <= v < s['addr'] + s['size']:
                return s['off'] + (v - s['addr']), s['nm']
        return None, None

    # enumerate all "@V...." / "@M...." style strings in rodata
    ro = by['.rodata']
    strings = {}
    for m in re.finditer(rb'@[VM][0-9A-Fa-f]{3}\x00', b[ro['off']:ro['off'] + ro['size']]):
        v = ro['addr'] + m.start()
        strings[v] = m.group()[:-1].decode()
    print('found', len(strings), 'view/manager names')
    for v, s in sorted(strings.items()):
        print('  %#08x %s' % (v, s))

    # which of them are referenced by a relocated pointer?
    r = by['.rel.dyn']
    n = r['size'] // 8
    refs = {}
    for i in range(n):
        off, info = struct.unpack_from('<II', b, r['off'] + i * 8)
        if (info & 0xff) == 23 and off + 4 <= len(b):
            add = struct.unpack_from('<I', b, off)[0]
            if add in strings:
                refs.setdefault(add, []).append(off)
    print('--- pointer refs to names')
    for v, offs in sorted(refs.items()):
        print('  %s (%#x) <- reloc at %s' % (strings[v], v, [hex(x) for x in offs]))
