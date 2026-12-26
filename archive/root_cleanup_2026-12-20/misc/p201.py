import re
p='/home/a7r3/sony-a6400-qemu-11.1.3/hw/misc/cxd90045_lens.c'
s=open(p).read()
anchor='lenslog_("1d d1=%d d2=%d pos=%d tgt=%d mv=%d",d1,d2,\n                         s->focus_pos,s->focus_target,s->focus_moving);\n                focuslog_("1D d1=%d d2=%d pos=%d tgt=%d mv=%d",d1,d2,\n                          s->focus_pos,s->focus_target,s->focus_moving);\n            }\n'
assert anchor in s, 'anchor missing'
ins='            /* fx201: env-gated 2nd-gen 0x45/0x46 focus-drive protocol (R8B=10:1 mode). */\n            if(id==0x46 && getenv("RM3_AF4546") && tx[id]>=4){\n                int16_t t46=(int16_t)lduw_le_p(pay+off+1);\n                lens_start_focus_move(s,(int32_t)t46,0,false);\n                r[1]=s->focus_moving?1:0;\n                lenslog_("46 tgt=%d pos=%d mv=%d",(int)t46,s->focus_pos,s->focus_moving);\n                focuslog_("46 tgt=%d pos=%d mv=%d",(int)t46,s->focus_pos,s->focus_moving);\n            }\n            if(id==0x45 && getenv("RM3_AF4546") && tx[id]>=20){\n                focuslog_("45 p4=%02x p5=%02x p6=%02x pos=%d",pay[off+4],pay[off+5],pay[off+6],s->focus_pos);\n            }\n'
s=s.replace(anchor, anchor+ins, 1)
open(p,'w').write(s)
print('patched OK')
