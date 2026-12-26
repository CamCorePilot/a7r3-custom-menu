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
for p in [r'dumps\ptp_shots\DSC00001.ARW',r'dumps\ptp_dl\DSC00001.ARW']:
    with open(p,'rb') as f: d=f.read(1<<20)
    t0=read_tags(d,8); ex=struct.unpack_from('<I',t0[0x8769][2],0)[0]
    t=read_tags(d,ex)
    et=t.get(0x829a); iso=t.get(0x8827); dt=t.get(0x9003)
    def rat(v):
        typ,cnt,vv=v; a,b=struct.unpack_from('<II',vv,0); return f'{a}/{b}' if b else str(a)
    print(p.split(chr(92))[-2], 'ExposureTime=',rat(et) if et else None,'ISO=',struct.unpack_from('<H',iso[2],0)[0] if iso else None,'DateTime=',dt[2].split(b'\x00')[0].decode() if dt else None)
