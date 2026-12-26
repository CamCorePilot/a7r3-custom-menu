# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\graphics.c'
d = open(P, 'rb').read().decode('utf-8')
old = '''    for (k = 0; k < L_TOTAL; k++) {
        float pos[2];
        float w, h;
        void *p = c->labels[k];
        if (k == L_TITLE) { pos[0] = 72; pos[1] = 8; w = 240; h = 34; }'''
assert d.count(old) == 1
new = '''    for (k = 0; k < A7_GFX_LABELS; k++) {
        float pos[2];
        float w, h;
        void *p = c->labels[k];
        if (k == L_TITLE) { pos[0] = 72; pos[1] = 8; w = 240; h = 34; }'''
d = d.replace(old, new)
old2 = '''        } else { pos[0] = 8; pos[1] = FOOTER_Y; w = 624; h = 24; }'''
assert d.count(old2) == 1
new2 = '''        } else if (k == L_FOOTER) { pos[0] = 8; pos[1] = FOOTER_Y; w = 624; h = 24; }
        else { pos[0] = -2000; pos[1] = -2000; w = 8; h = 8; }   /* spare slots, never painted */'''
d = d.replace(old2, new2)
open(P, 'wb').write(d.encode('utf-8'))
print('create now constructs all 40 labels (3 spare, off-screen)')
