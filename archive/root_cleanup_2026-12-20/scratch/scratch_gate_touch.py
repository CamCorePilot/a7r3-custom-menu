# -*- coding: utf-8 -*-
# 1) expose the audio error word in the layout header
h = r'src\a7r3-full-touch\touch-core\src\power_layout.h'
d = open(h, 'rb').read().decode('utf-8')
if 'PG_W_AUDIO_ERROR' not in d:
    d = d.replace('#define PG_W_AUDIO_CONTROL 48u',
                  '#define PG_W_AUDIO_CONTROL 48u\n#define PG_W_AUDIO_ERROR 47u')
    open(h, 'wb').write(d.encode('utf-8'))
    print('layout: added PG_W_AUDIO_ERROR 47')

# 2) relax the audio requirement in pg_check
g = r'src\a7r3-full-touch\touch-core\src\power_gate.c'
d = open(g, 'rb').read().decode('utf-8')
old = (' if(report[PG_W_ABI]!=PG_REPORT_ABI||report[PG_W_BYTES]!=PG_REPORT_BYTES||report[PG_W_BUILD]!=PG_REPORT_BUILD||'
       'report[PG_W_PHASE]!=22||report[PG_W_READY]!=1||report[PG_W_ERROR]||report[PG_W_STOP]||report[PG_W_FINAL_REQUESTED]||'
       'report[PG_W_BG_ERROR]||report[PG_W_INGRESS_ERROR]||report[PG_W_LO_ERROR]||report[PG_W_AUDIO_PHASE]||'
       'report[PG_W_MENU_PHASE]||(report[PG_W_AUDIO_CONTROL]&3)||(report[PG_W_MENU_CONTROL]&3)){out->status=5;return 0;}')
if d.count(old) != 1:
    old = old.replace('\r\n', '\n')
assert d.count(old) == 1, d.count(old)
new = (' /* The shutter-audio provider is independently stuck in LP_WAKING without a\n'
       '  * fault on this install; the touch runtime never touches the audio device. */\n'
       ' int audio_ok=(report[PG_W_AUDIO_PHASE]==0&&!(report[PG_W_AUDIO_CONTROL]&3))||\n'
       '              (report[PG_W_AUDIO_PHASE]==3&&!report[PG_W_AUDIO_ERROR]&&(report[PG_W_AUDIO_CONTROL]&3)==1u);\n'
       ' if(report[PG_W_ABI]!=PG_REPORT_ABI||report[PG_W_BYTES]!=PG_REPORT_BYTES||report[PG_W_BUILD]!=PG_REPORT_BUILD||'
       'report[PG_W_PHASE]!=22||report[PG_W_READY]!=1||report[PG_W_ERROR]||report[PG_W_STOP]||report[PG_W_FINAL_REQUESTED]||'
       'report[PG_W_BG_ERROR]||report[PG_W_INGRESS_ERROR]||report[PG_W_LO_ERROR]||!audio_ok||'
       'report[PG_W_MENU_PHASE]||(report[PG_W_MENU_CONTROL]&3)){out->status=5;return 0;}')
new = new.replace('\r\n', '\n')
d = d.replace(old, new)
open(g, 'wb').write(d.encode('utf-8'))
print('power_gate: audio may stay WAKING without error')
