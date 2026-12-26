import struct
d=open(r'C:/Codex document/a7r3_fw_v310/dumps/emu/diagbuild/fwroot/nflasha15/export/lib/libObj.so','rb').read()
for imm in (0x2285,0x2286,0x2287,0x2299,0x229A):
    imm4=(imm>>12)&0xF; imm3=(imm>>8)&7; imm8=imm&0xFF
    h1=0xF240|(((imm4>>3)&1)<<10)|(imm4&7)
    found=[]
    for rd in range(16):
        h2=(imm3<<12)|(rd<<8)|imm8
        b=struct.pack('<HH',h1,h2)
        start=0
        while True:
            i=d.find(b,start)
            if i<0: break
            found.append((i,rd)); start=i+1
    found.sort()
    print(hex(imm), len(found), [(hex(i),'r'+str(r)) for i,r in found[:20]])
