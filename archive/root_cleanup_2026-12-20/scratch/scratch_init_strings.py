import re, sys
p = r'unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha3_unpacked\initrd.img_unpacked\sbin\init'
b = open(p, 'rb').read()
print('size', len(b))
print('e_entry bytes', b[:0x40].hex())
for m in re.finditer(rb'[\x20-\x7e]{4,}', b):
    s = m.group().decode()
    print(f'{m.start():06x} {s}')
