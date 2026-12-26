import struct
def read_tags(d,off):
    n=struct.unpack_from('<H',d,off)[0]; out={}
    for i in range(n):
        e=d[off+2+i*12:off+14+i*12]
        tag,typ,cnt=struct.unpack_from('<HHI',e,0)
        sz={1:1,2:1,3:2,4:4,5:8,7:1,9:4,10:8,11:4,12:8}.get(typ,1)*cnt
        v = e[8:12] if sz<=4 else d[struct.unpack_from('<I',e[8:12],0)[0]:][:min(sz,64)]
        out[tag]=(typ,cnt,v)
    return out
def fmt(k,typ,cnt,v):
    if typ==3: v=struct.unpack_from('<H',v,0)[0]
    elif typ==4: v=struct.unpack_from('<I',v,0)[0]
    elif typ==2: v=v.split(b'\x00')[0].decode('ascii','replace')
    return '  0x%04x t%d c%d %s'%(k,typ,cnt,repr(v) if not isinstance(v,(bytes,bytearray)) or cnt<=2 else '<%dB>'%len(v))
def show(path,exif=False):
    with open(path,'rb') as f: d=f.read(1<<20)
    t0=read_tags(d,8)
    priv=struct.unpack_from('<I',t0[0x14a][2],0)[0]
    print(path,'privIFD@0x%x'%priv)
    for k in sorted(read_tags(d,priv)): 
        typ,cnt,v=read_tags(d,priv)[k]; print(fmt(k,typ,cnt,v))
    if exif:
        ex=struct.unpack_from('<I',t0[0x8769][2],0)[0]
        print('exifIFD@0x%x'%ex)
        for k in sorted(read_tags(d,ex)):
            typ,cnt,v=read_tags(d,ex)[k]
            if k in (0xa005,0xa002,0x9400,0xc4a5,0x8769,0x8825,0x8298,0xa433,0xa430): print(fmt(k,typ,cnt,v))
show(r'dumps\ptp_dl\DSC00001.ARW')
show(r'dumps\ptp_shots\DSC00001.ARW',exif=True)
