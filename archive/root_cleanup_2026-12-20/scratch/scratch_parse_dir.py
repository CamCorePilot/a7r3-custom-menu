import struct
import glob

for path in sorted(glob.glob(r'dumps\s1\dir_*.bin')):
    d = open(path, 'rb').read()
    blk = path.split('_')[-1].split('.')[0]
    print('=== block', blk)
    o = 0
    while o + 8 <= len(d):
        n_in, rec_len, name_len, ftype = struct.unpack_from('<IHBB', d, o)
        if rec_len < 8 or o + rec_len > len(d):
            print('  bad rec at', o, rec_len)
            break
        name = d[o + 8:o + 8 + name_len].decode('latin1')
        if n_in:
            print(f'  off {o:4d} ino {n_in:6d} ft {ftype} {name}')
        o += rec_len
