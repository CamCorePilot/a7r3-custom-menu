import struct
with open(r'dumps\ptp_shots\DSC00001.ARW','rb') as f:
    # sample pixels around strip offset 405504
    f.seek(405504)
    head = f.read(64)
    import random
    random.seed(1)
    vals=[]
    for _ in range(200):
        x = random.randrange(8000); y = random.randrange(5320)
        f.seek(405504 + (y*8000+x)*2)
        v = struct.unpack('<H', f.read(2))[0]
        vals.append(v)
    hi = [v for v in vals if v & 0x3]
    print('first64:', head[:16].hex(), '...', head[-8:].hex())
    print('samples: max=',max(vals),'min=',min(vals),'low2bit_nonzero=',len(hi),'/200')
    # also check ptp_dl sample header
with open(r'dumps\ptp_dl\DSC00001.ARW','rb') as f:
    d=f.read(65536)
off=struct.unpack_from('<I',d,8+2+19*12+4)[0] if False else None
# private IFD at 0x20346 per IFD0; parse its tags fully
def read_tags(d,off):
    n=struct.unpack_from('<H',d,off)[0]; out={}
    for i in range(n):
        e=d[off+2+i*12:off+14+i*12]
        tag,typ,cnt=struct.unpack_from('<HHI',e,0)
        sz={1:1,2:1,3:2,4:4,5:8,7:1,9:4,10:8,11:4,12:8}.get(typ,1)*cnt
        v = e[8:12] if sz<=4 else d[struct.unpack_from('<I',e[8:12],0)[0]:][:min(sz,64)]
        out[tag]=(typ,cnt,v)
    return out
t=read_tags(d,0x20346)
print('private IFD tags:', [hex(k) for k in sorted(t)])
for k in sorted(t):
    typ,cnt,v=t[k]
    if typ==3: v=struct.unpack_from('<H',v,0)[0]
    elif typ==4: v=struct.unpack_from('<I',v,0)[0]
    elif typ==2: v=v.split(b'\x00')[0].decode('ascii','replace')
    print(f'  0x{k:04x} t{typ} c{cnt} {v!r}' if cnt<=4 else f'  0x{k:04x} t{typ} c{cnt} <{len(v)}B>')
