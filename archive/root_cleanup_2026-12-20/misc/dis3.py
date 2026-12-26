base=open(r'C:\Codex document\a7r3_fw_v310\libObj_copy.so','rb').read()
import struct
# search movw/movt patterns for 0x2287: movw Rd,#0x2287 => encoding f44x? Use simple scan: find 16-bit const 0x2287 in likely immediate positions via capstone scan around data refs
# quick: search bytes 87 22 (little endian halfword)
hits=[]
i=0
while True:
    j=base.find(b'\x87\x22',i)
    if j<0: break
    hits.append(j)
    i=j+1
print('halfword 0x2287 hits:',len(hits))
print([hex(h) for h in hits[:60]])
