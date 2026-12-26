import re,shutil,os
p=os.path.expanduser('~/sony-a6400-qemu-11.1.3/hw/misc/cxd90045_lens.c')
bak=p+'.bak-fx226'
src=open(p).read()
if not os.path.exists(bak):
    shutil.copy2(p,bak)
else:
    print('bak exists, using as-is')
anchor='static uint16_t lens_fill_cyclic_status(Cxd90045LensState *s, uint8_t *out);'
assert src.count(anchor)==1
if 'static void lens_ble_poll(Cxd90045LensState *s);' not in src:
    src=src.replace(anchor, anchor+'\nstatic void lens_ble_poll(Cxd90045LensState *s);',1)
anchor2='    if ((s->uart_cr & 0x201)==0x201)\n        lens_send_bl_reply(s, 0, 0x41, rsp, lens_fill_cyclic_status(s, rsp));'
assert src.count(anchor2)==1, src.count(anchor2)
if 'lens_ble_poll(s);\n    if ((s->uart_cr' not in src:
    src=src.replace(anchor2,'    lens_ble_poll(s);  /* fx226: BLE key pipe must drain on lens-side cyclic tick */\n'+anchor2,1)
open(p,'w').write(src)
print('patched ok')
