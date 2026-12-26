# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
old = 'if(col<4u&&row<3u&&q<12u){s.v7_selected=q;v7s_quick_caught(&s.v7,q);}'
assert d.count(old) == 1
new = 'if(col<4u&&row<3u&&q<12u){s.v7_selected=q;(void)a7_gfx_update_caught(&s.gfx,q,0,0);}'
d = d.replace(old, new)
open(P, 'wb').write(d.encode('utf-8'))
print('touch hit now redraws through a7_gfx (was v7s -> would crash on first tap)')
