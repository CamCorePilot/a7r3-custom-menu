# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')

# 1) include + state
if 'v7_screen.h' not in d:
    d = d.replace('#include "product.h"', '#include "product.h"\n#include "v7_screen.h"', 1)
anchor = 'uint32_t readonly_check;'
assert d.count(anchor) == 1
d = d.replace(anchor, anchor + 'struct v7s_context v7;')

# 2) draw through the v7 quick screen
old = 'static int draw(void*p,uint32_t row,uint32_t selected,uint32_t state){(void)p;return a7_gfx_update_caught(&s.gfx,row,selected,state);}'
assert d.count(old) == 1
new = 'static int draw(void*p,uint32_t row,uint32_t selected,uint32_t state){(void)p;(void)selected;(void)state;if(!s.v7.status)return 0;return v7s_quick_caught(&s.v7,row<12u?row:0u);}'
d = d.replace(old, new)

# 3) content hooks (implemented here, declared in lean_view.h)
anchor2 = 'static int diagnostic_request(uint32_t op,struct mp_report*out){'
assert d.count(anchor2) == 1
hooks = ('int mp_view_content_open(void){\n'
         ' if(s.v7.status)return 1;\n'
         ' uint32_t w=s.gfx.before.widget;\n'
         ' if(!w)return 0;\n'
         ' return v7s_create_caught(&s.v7,&s.a.graphics,w);\n'
         '}\n'
         'void mp_view_content_close(void){if(s.v7.status)v7s_destroy_caught(&s.v7);}\n')
d = d.replace(anchor2, hooks + anchor2)
open(P, 'wb').write(d.encode('utf-8'))
print('product.c wired: v7 content open/close + draw')
