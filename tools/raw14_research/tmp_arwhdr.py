import struct, sys
def parse(path):
    with open(path,'rb') as f:
        d = f.read(16384)
    bo = '<' if d[:2]==b'II' else '>'
    off = struct.unpack_from(bo+'I', d, 4)[0]
    n = struct.unpack_from(bo+'H', d, off)[0]
    tags = {}
    for i in range(n):
        e = d[off+2+i*12: off+2+(i+1)*12]
        tag, typ, cnt = struct.unpack_from(bo+'HHI', e, 0)
        val = e[8:12]
        tags[tag]=(typ,cnt,val)
    def get(tag):
        if tag not in tags: return None
        typ,cnt,val = tags[tag]
        sz = {1:1,2:1,3:2,4:4,5:8,7:1,9:4,10:8}[typ]*cnt
        if sz<=4: return val
        return d[struct.unpack_from(bo+'I',val,0)[0]:][:min(sz,200)]
    out = {'file':path.split('\\')[-1],'size':__import__('os').path.getsize(path)}
    for name,t in [('Make',271),('Model',272),('W',256),('H',257),('BitsPerSample',258),('Compression',259),('PhotoInt',262),('SamplesPerPixel',277),('SampleFormat',338),('StripOffsets',273),('RowsPerStrip',278),('StripCounts',279),('TileW',322),('TileL',323),('SubIFDs',330),('SonyMake',0x2a)]:
        v = get(t)
        if isinstance(v,bytes):
            try: v = v.split(b'\x00')[0].decode('ascii','replace')
            except: v = repr(v[:40])
        out[name]=v
    print(out)
for p in [r'dumps\ptp_shots\DSC00001.ARW', r'dumps\ptp_dl\DSC00001.ARW']:
    parse(p)
