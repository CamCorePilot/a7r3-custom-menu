# -*- coding: utf-8 -*-
import io

# A) v7_screen.h: declare exception-guarded wrappers
p = r'src\a7r3-native-ui\menu-ui\v7_screen.h'
d = open(p, 'rb').read().decode('utf-8')
add = '''
/* exception-guarded wrappers (graphics_catch.cpp) */
int v7s_create_caught(struct v7s_context *c, const struct a7_gfx_api *api, uint32_t widget);
int v7s_quick_caught(struct v7s_context *c, unsigned selected);
void v7s_destroy_caught(struct v7s_context *c);
'''
if 'v7s_create_caught' not in d:
    d = d.replace('#endif', add + '#endif')
    open(p, 'wb').write(d.encode('utf-8'))
    print('v7_screen.h: wrappers declared')

# B) graphics_catch.cpp: implement them
p = r'src\a7r3-native-ui\menu-ui\graphics_catch.cpp'
d = open(p, 'rb').read().decode('utf-8')
if 'v7s_create_caught' not in d:
    d = d.replace('#include "graphics.h"', '#include "graphics.h"\n#include "v7_screen.h"')
    d += ('extern "C" int v7s_create_caught(struct v7s_context*c,const struct a7_gfx_api*a,uint32_t w)'
          '{try{return v7s_create(c,a,w);}catch(...){c->status=90;return 0;}}\n'
          'extern "C" int v7s_quick_caught(struct v7s_context*c,unsigned sel)'
          '{try{return v7s_quick(c,sel);}catch(...){c->status=91;return 0;}}\n'
          'extern "C" void v7s_destroy_caught(struct v7s_context*c)'
          '{try{v7s_destroy(c);}catch(...){c->status=92;}}\n')
    open(p, 'wb').write(d.encode('utf-8'))
    print('graphics_catch.cpp: wrappers added')

# C) lean_view.h: declare the view content hooks
p = r'src\a7r3-native-ui\menu-ui\lean_view.h'
d = open(p, 'rb').read().decode('utf-8')
if 'mp_view_content_open' not in d:
    d = d.replace('#endif', '/* content hooks implemented by product.c (v7 screen) */\n'
                  'int mp_view_content_open(void);\nvoid mp_view_content_close(void);\n#endif')
    open(p, 'wb').write(d.encode('utf-8'))
    print('lean_view.h: content hooks declared')

# D) lean_view.c: entry/exit use the v7 content instead of the gfx shutter page
p = r'src\a7r3-native-ui\menu-ui\lean_view.c'
d = open(p, 'rb').read().decode('utf-8')
old_entry = ('static void entry(struct a7_lean_view*v){v->report->entry_tid=owner(v);v->report->entry++;'
             'if(v->graphics&&a7_gfx_create_caught(v->graphics)&&v->control&&mp_page_open(v->control))v->serial=v->control->report.serial;}')
new_entry = ('static void entry(struct a7_lean_view*v){v->report->entry_tid=owner(v);v->report->entry++;'
             'if(mp_view_content_open()&&v->control&&mp_page_open(v->control))v->serial=v->control->report.serial;}')
assert d.count(old_entry) == 1
d = d.replace(old_entry, new_entry)
old_exit = ('static void exit_view(struct a7_lean_view*v){owner(v);v->report->exit++;if(v->control&&v->serial)mp_page_exit(v->control,v->serial);if(v->graphics)a7_gfx_destroy_caught(v->graphics);}')
new_exit = ('static void exit_view(struct a7_lean_view*v){owner(v);v->report->exit++;if(v->control&&v->serial)mp_page_exit(v->control,v->serial);mp_view_content_close();}')
assert d.count(old_exit) == 1
d = d.replace(old_exit, new_exit)
open(p, 'wb').write(d.encode('utf-8'))
print('lean_view.c: entry/exit switched to v7 content')
