# -*- coding: utf-8 -*-
P = r'src\a7r3-boot-runtime\startup-owner\autoload\touch_owner_gate.c'
d = open(P, 'rb').read().decode('utf-8')
old = (' if(s->error||s->audio.phase!=LP_ACTIVE||s->menu.control.phase!=LP_ACTIVE||\r\n'
       '    (s->audio.word&3)||(s->menu.control.word&3))return 0;')
if d.count(old) != 1:
    old = old.replace('\r\n', '\n')
assert d.count(old) == 1, d.count(old)
new = (' /* Audio is accepted while its provider is independently stuck in WAKING\r\n'
       '  * without a fault (shutter-audio startup defect); the touch runtime does\r\n'
       '  * not use the audio device, and the menu provider still has to be ACTIVE. */\r\n'
       ' int audio_ok=(s->audio.phase==LP_ACTIVE&&!(s->audio.word&3))||\r\n'
       '              (s->audio.phase==LP_WAKING&&!s->audio.error&&(s->audio.word&3)==1u);\r\n'
       ' if(s->error||!audio_ok||s->menu.control.phase!=LP_ACTIVE||\r\n'
       '    (s->menu.control.word&3))return 0;')
new = new.replace('\r\n', '\n')
d = d.replace(old, new)
open(P, 'wb').write(d.encode('utf-8'))
print('gate relaxed: audio may stay WAKING without error')
