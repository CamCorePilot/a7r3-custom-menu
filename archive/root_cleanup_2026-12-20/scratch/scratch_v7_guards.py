# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
subs = [
    ('if(s.gfx.report.uncertain||s.gfx.layer_live||s.gfx.label_live){hold(45);return;}',
     'if(s.gfx.report.uncertain||s.gfx.layer_live||s.gfx.label_live||s.v7.status){hold(45);return;}'),
    ('if(s.gfx.report.uncertain||s.gfx.layer_live||s.gfx.label_live){hold(86);return;}',
     'if(s.gfx.report.uncertain||s.gfx.layer_live||s.gfx.label_live||s.v7.status){hold(86);return;}'),
    ('if(s.r.view_live||s.gfx.report.uncertain||s.gfx.layer_live||s.gfx.label_live||mp_page_needs_tick(&s.page)',
     'if(s.r.view_live||s.gfx.report.uncertain||s.gfx.layer_live||s.gfx.label_live||s.v7.status||mp_page_needs_tick(&s.page)'),
    ('&&!s.gfx.label_live&&s.r.phase==MP_RESIDENT',
     '&&!s.gfx.label_live&&!s.v7.status&&s.r.phase==MP_RESIDENT'),
]
for old, new in subs:
    if d.count(old) != 1:
        print('MISS', d.count(old), old[:70])
        raise SystemExit(1)
    d = d.replace(old, new)
open(P, 'wb').write(d.encode('utf-8'))
print('guards now treat a live v7 context as busy')
