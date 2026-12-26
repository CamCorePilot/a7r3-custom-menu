# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
old = ''' uint32_t vm=0,vs=0,cur=0,cell=0,w=0;
 s.gfx.report.reads=10;                     /* stage trace: 10..19 */
 if(!s.a.reader||!s.a.view_manager_global){s.gfx.report.reads=11;return 0;}
 s.gfx.report.font_id=s.a.view_manager_global;
 if(!s.a.reader(s.a.reader_context,s.a.view_manager_global,&vm,4)){s.gfx.report.reads=12;return 0;}
 s.gfx.report.before_layers=vm;'''
assert d.count(old) == 1
new = ''' uint32_t vm=0,vs=0,cur=0,cell=0,w=0;
 extern void*dlsym(void*,const char*);
 s.gfx.report.reads=10;                     /* stage trace: 10..19 */
 if(!s.a.reader){s.gfx.report.reads=11;return 0;}
 void**pvm=(void**)dlsym(0,"pViewManager");
 if(!pvm){s.gfx.report.reads=17;return 0;}
 vm=(uint32_t)(uintptr_t)*pvm;
 s.gfx.report.font_id=(uint32_t)(uintptr_t)pvm;
 if(vm<0x1000u){s.gfx.report.reads=12;return 0;}
 s.gfx.report.before_layers=vm;'''
d = d.replace(old, new)
open(P, 'wb').write(d.encode('utf-8'))
print('install_input_hook now uses dlsym("pViewManager")')
