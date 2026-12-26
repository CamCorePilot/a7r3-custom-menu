import io

P = r'src\a7r3-native-ui\menu-ui\audio_transaction.c'
d = open(P, 'rb').read().decode('utf-8')
ANCHOR = ('  return MAT_OK; /* Menu/power may resume; sound remains explicitly unavailable. */\r\n'
          ' }\r\n'
          ' if(o.stop||o.fatal||o.phase==4||o.phase==5||o.phase==6)return MAT_CLOSED;\r\n')
assert d.count(ANCHOR) == 1, d.count(ANCHOR)
INSERT = (
    ' /* The exact fresh-v3 backend sits in an empty stage-5 set while the original\r\n'
    '  * sound path is unavailable: no allocation, SID or registration has begun, so\r\n'
    '  * a supervisor error there cannot describe retained audio. Power/UI may\r\n'
    '  * proceed; no resume or playback is authorised by this observation. */\r\n'
    ' if(power&&o.empty_audio&&o.phase==1&&o.stage==5&&!o.stop&&!o.fatal&&!o.error&&!o.automatic&&closed(&o)){\r\n'
    '  c->report.query_fresh=1;c->report.observed_desired=o.desired;c->report.qualified=0;\r\n'
    '  c->report.gate=o.gate;c->report.automatic=0;c->report.new_generation=o.generation;\r\n'
    '  c->report.capture=o.capture;c->report.observed_control=o.control;\r\n'
    '  return MAT_OK; /* Menu/power may resume; sound remains explicitly unavailable. */\r\n'
    ' }\r\n')
head = '  return MAT_OK; /* Menu/power may resume; sound remains explicitly unavailable. */\r\n }\r\n'
d2 = d.replace(ANCHOR, head + INSERT + ' if(o.stop||o.fatal||o.phase==4||o.phase==5||o.phase==6)return MAT_CLOSED;\r\n')
assert d2 != d
open(P, 'wb').write(d2.encode('utf-8'))
print('patched')
