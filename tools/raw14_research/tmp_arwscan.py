import struct, glob, os
def info(p):
    with open(p,'rb') as f: d=f.read(1<<20)
    n=struct.unpack_from('<H',d,8)[0]
    priv=None
    for i in range(n):
        e=d[8+2+i*12:22+i*12]
        tag=struct.unpack_from('<H',e,0)[0]
        if tag==0x14a: priv=struct.unpack_from('<I',e[8:12],0)[0]
    t=read_tags(d,priv)
    g=lambda k: struct.unpack_from('<H' if t[k][0]==3 else '<I',t[k][2],0)[0]
    return os.path.basename(os.path.dirname(p))+'/'+os.path.basename(p), g(0x100), g(0x101), g(0x102), g(0x103), os.path.getsize(p)
def read_tags(d,off):
    n=struct.unpack_from('<H',d,off)[0]; out={}
    for i in range(n):
        e=d[off+2+i*12:off+14+i*12]
        tag,typ,cnt=struct.unpack_from('<HHI',e,0)
        sz={1:1,2:1,3:2,4:4,5:8,7:1,9:4,10:8,11:4,12:8}.get(typ,1)*cnt
        out[tag]=(typ,cnt, e[8:12] if sz<=4 else d[struct.unpack_from('<I',e[8:12],0)[0]:][:16])
    return out
files=sorted(glob.glob('dumps/**/*.ARW',recursive=True))+sorted(glob.glob('photos/**/*.ARW',recursive=True))+sorted(glob.glob('photos8/**/*.ARW',recursive=True))
for p in files:
    try: print(info(p))
    except Exception as ex: print(p,'ERR',ex)
print('total',len(files))
