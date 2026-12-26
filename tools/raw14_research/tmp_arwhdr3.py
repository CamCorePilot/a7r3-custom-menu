import struct
def read_ifd(d, off):
    bo = '<' if d[:2]==b'II' else '>'
    n = struct.unpack_from(bo+'H', d, off)[0]
    tags = {}
    for i in range(n):
        e = d[off+2+i*12: off+2+(i+1)*12]
        tag, typ, cnt = struct.unpack_from(bo+'HHI', e, 0)
        sz = {1:1,2:1,3:2,4:4,5:8,7:1,9:4,10:8,11:4,12:8}.get(typ,1)*cnt
        if sz<=4: v = e[8:12]
        else:
            o = struct.unpack_from(bo+'I',e[8:12],0)[0]
            v = d[o:o+min(sz,4096)]
        tags[tag]=(typ,cnt,v)
    nxt = struct.unpack_from(bo+'I', d, off+2+n*12)[0]
    return tags, nxt, bo

def val(d,t):
    typ,cnt,v = t
    if typ==3 and cnt==1: return struct.unpack_from('<H',v,0)[0]
    if typ==4 and cnt==1: return struct.unpack_from('<I',v,0)[0]
    if typ==2: return v.split(b'\x00')[0].decode('ascii','replace')
    return v[:24]

with open(r'dumps\ptp_shots\DSC00001.ARW','rb') as f:
    d = f.read(1<<20)
bo = '<'
seen=set(); queue=[8]; depth=0
while queue and depth<12:
    off = queue.pop(0)
    if off in seen or off==0: continue
    seen.add(off)
    tags,nxt,bo = read_ifd(d,off)
    name = 'IFD0' if off==8 else ('Exif' if 0x8769 in tags else '?')
    keys = ['Make','Model','W','H','Bits','Comp','Photo','SPP','SampleFmt','Offs','RPS','Counts','TileW','TileL','SubIFD','SonyPriv','0x7034','XRes','YRes','ResUnit']
    keymap = {'Make':271,'Model':272,'W':256,'H':257,'Bits':258,'Comp':259,'Photo':262,'SPP':277,'SampleFmt':338,'Offs':273,'RPS':278,'Counts':279,'TileW':322,'TileL':323,'SubIFD':330,'SonyPriv':0x2a,'0x7034':0x7034,'XRes':282,'YRes':283,'ResUnit':296,'ExifSub':0x8769,'SubIFDs':0x14a}
    info = {}
    for k,t in keymap.items():
        if t in tags:
            v = val(d,tags[t])
            if k in ('SubIFD','SubIFDs','SonyPriv'):
                v = hex(v) if isinstance(v,int) else repr(v)
            info[k]=v
    # queue sub-ifds
    for t in (330,0x8769,0x14a,0x7034):
        if t in tags:
            typ,cnt,v = tags[t]
            if typ==4:
                queue.append(struct.unpack_from('<I',v,0)[0])
            elif typ==3:
                queue.append(struct.unpack_from('<H',v,0)[0])
            else:
                for i in range(cnt):
                    queue.append(struct.unpack_from('<I',v,i*4)[0])
    print(f'ifd@0x{off:x} tags={len(tags)}', info)
    if nxt: queue.append(nxt)
    depth+=1
