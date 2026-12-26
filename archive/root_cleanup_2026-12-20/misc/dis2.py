import capstone
from capstone import *
base=open(r'C:\Codex document\a7r3_fw_v310\libObj_copy.so','rb').read()
md=Cs(CS_ARCH_ARM,CS_MODE_THUMB)
print('=== around 0xab332c ===')
for i in md.disasm(base[0xab3240:0xab3420],0xab3240):
    print('%08x  %-8s %s'%(i.address,i.mnemonic,i.op_str))
