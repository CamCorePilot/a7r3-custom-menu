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
def show(path):
    with open(path,'rb') as f: d=f.read(1<<20)
    t0=read_tags(d,8)
    priv=struct.unpack_from('<I',t0[0x14a][2],0)[0]
    t=read_tags(d,priv)
    print(path,'privIFD@0x%x'%priv)
    for k in sorted(t):
        typ,cnt,v=t[k]
        if typ==3: v=struct.unpack_from('<H',v,0)[0]
        elif typ==4: v=struct.unpack_from('<I',v,0)[0]
        elif typ==2: v=v.split(b'\x00')[0].decode('ascii','replace')
        print('  0x%04x t%d c%d %s'%(k,typ,cnt,repr(v) if cnt<=2 else '<%dB>'%len(v)))
show(r'dumps\ptp_shots\DSC00001.ARW')
show(r'dumps\ptp_dl\DSC00001.ARW')
