import sys
p='/home/a7r3/sony-a6400-qemu-11.1.3/hw/misc/cxd90045_lens.c'
src=open(p).read()
old1='            /* fx186 R11: env-gated single-byte override for record 8 reply'
assert src.count(old1)==1, 'anchor1'
new1='            /* fx203: record 8 reply byte10=1 by default -> uc_FocusActuatorType 0x2286\n             * (2nd-gen AF protocol via 0x45/0x46, factor 2623 not set). Evidence: libObj\n             * 0xa262f6/0xa2d2d4 field tables (raw==0 -> 0x2285, raw!=0 -> 0x2286),\n             * fx196/197/198 dynamic single-field probes, fx201/202 native drive.\n             * RM3_R8B override below still wins when set. */\n            if(id==8 && rx[id]>10) r[10]=1;\n'+old1
src=src.replace(old1,new1)
assert src.count('id==0x46 && getenv("RM3_AF4546")')==1
assert src.count('id==0x45 && getenv("RM3_AF4546")')==1
src=src.replace('id==0x46 && getenv("RM3_AF4546")','id==0x46 && !getenv("RM3_NOAF4546")')
src=src.replace('id==0x45 && getenv("RM3_AF4546")','id==0x45 && !getenv("RM3_NOAF4546")')
open(p,'w').write(src)
print('patched ok')
