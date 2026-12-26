# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
old = '''static int install_input_hook(void){
 if(s.hook_cell)return 1;
 uint32_t vm=0,vs=0,cur=0,cell=0;
 if(!s.a.reader||!s.a.view_manager_global)return 0;
 if(!s.a.reader(s.a.reader_context,s.a.view_manager_global,&vm,4)||vm<0x1000u)return 0;
 if(!s.a.reader(s.a.reader_context,vm+0x14u,&vs,4)||vs<0x1000u)return 0;
 cell=vs+0x14u;
 if(!s.a.reader(s.a.reader_context,cell,&cur,4)||cur<0x1000u)return 0;
 *(volatile uint32_t*)(uintptr_t)cell=(uint32_t)(uintptr_t)input_hook;
 s.hook_cell=cell;s.hook_prev=cur;
 s.gfx.report.reads=1;s.gfx.report.label=cell;s.gfx.report.screen=cur;
 return 1;
}'''
assert d.count(old) == 1
new = '''static int install_input_hook(void){
 if(s.hook_cell)return 1;
 uint32_t vm=0,vs=0,cur=0,cell=0,w=0;
 s.gfx.report.reads=10;                     /* stage trace: 10..19 */
 if(!s.a.reader||!s.a.view_manager_global){s.gfx.report.reads=11;return 0;}
 s.gfx.report.font_id=s.a.view_manager_global;
 if(!s.a.reader(s.a.reader_context,s.a.view_manager_global,&vm,4)){s.gfx.report.reads=12;return 0;}
 s.gfx.report.before_layers=vm;
 if(!s.a.reader(s.a.reader_context,vm+0x14u,&vs,4)){s.gfx.report.reads=13;return 0;}
 s.gfx.report.before_screens=vs;
 if(!s.a.reader(s.a.reader_context,vs+8u,&w,4)){s.gfx.report.reads=14;return 0;}
 s.gfx.report.after_layers=w;
 cell=vs+0x14u;
 if(!s.a.reader(s.a.reader_context,cell,&cur,4)){s.gfx.report.reads=15;return 0;}
 s.gfx.report.after_screens=cur;
 if(vm<0x1000u||vs<0x1000u||cur<0x1000u){s.gfx.report.reads=16;return 0;}
 *(volatile uint32_t*)(uintptr_t)cell=(uint32_t)(uintptr_t)input_hook;
 s.hook_cell=cell;s.hook_prev=cur;
 s.gfx.report.reads=1;s.gfx.report.label=cell;s.gfx.report.screen=cur;
 return 1;
}'''
d = d.replace(old, new)
open(P, 'wb').write(d.encode('utf-8'))
print('install_input_hook now records a step trace in gfx.report')
