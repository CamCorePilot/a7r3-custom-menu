import capstone
from capstone import *
base=open(r'C:\Codex document\a7r3_fw_v310\libObj_copy.so','rb').read()
print('size',hex(len(base)))
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
md.detail=False
start=0xa26280
end=0xa26360
code=base[start:end]
for i in md.disasm(code,start):
    print('%08x  %-8s %s'%(i.address,i.mnemonic,i.op_str))
