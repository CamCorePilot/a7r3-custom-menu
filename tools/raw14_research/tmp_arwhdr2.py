import struct
def dump(path):
    with open(path,'rb') as f:
        d = f.read(65536)
    bo = '<' if d[:2]==b'II' else '>'
    off = struct.unpack_from(bo+'I', d, 4)[0]
    n = struct.unpack_from(bo+'H', d, off)[0]
    print(path, 'IFD0 tags:', n, 'ifd_off:', off)
    for i in range(n):
        e = d[off+2+i*12: off+2+(i+1)*12]
        tag, typ, cnt = struct.unpack_from(bo+'HHI', e, 0)
        valraw = e[8:12]
        sz = {1:1,2:1,3:2,4:4,5:8,7:1,9:4,10:8,11:4,12:8}.get(typ,1)*cnt
        if sz<=4:
            v = valraw if typ!=2 else valraw.split(b'\x00')[0]
        else:
            o = struct.unpack_from(bo+'I',valraw,0)[0]
            v = d[o:o+min(sz,64)]
        print(f'  tag=0x{tag:04x} typ={typ} cnt={cnt} val={v!r}')
dump(r'dumps\ptp_shots\DSC00001.ARW')
