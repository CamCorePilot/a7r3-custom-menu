# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\v7_screen.h'
d = open(P, 'rb').read().decode('utf-8')
old = '''/* exception-guarded wrappers (graphics_catch.cpp) */
int v7s_create_caught(struct v7s_context *c, const struct a7_gfx_api *api, uint32_t widget);
int v7s_quick_caught(struct v7s_context *c, unsigned selected);
void v7s_destroy_caught(struct v7s_context *c);'''
new = '''/* exception-guarded wrappers (graphics_catch.cpp) */
#ifdef __cplusplus
extern "C" {
#endif
int v7s_create_caught(struct v7s_context *c, const struct a7_gfx_api *api, uint32_t widget);
int v7s_quick_caught(struct v7s_context *c, unsigned selected);
void v7s_destroy_caught(struct v7s_context *c);
#ifdef __cplusplus
}
#endif'''
assert d.count(old) == 1
open(P, 'wb').write(d.replace(old, new).encode('utf-8'))
print('v7_screen.h: extern C guard added')
