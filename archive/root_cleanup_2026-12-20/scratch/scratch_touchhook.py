# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')

# 1) state fields
anchor = 'uint32_t key_probe;'
assert d.count(anchor) == 1
d = d.replace(anchor, anchor + 'uint32_t hook_cell,hook_prev,hook_down_x,hook_down_y,hook_down_ok,v7_selected;')

# 2) hook + install/uninstall, placed before mp_view_content_open
anchor2 = 'int mp_view_content_open(void){'
assert d.count(anchor2) == 1
hook = '''static void input_hook(void*event);
static int install_input_hook(void){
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
}
static void uninstall_input_hook(void){
 if(!s.hook_cell)return;
 if(*(volatile uint32_t*)(uintptr_t)s.hook_cell==(uint32_t)(uintptr_t)input_hook)
  *(volatile uint32_t*)(uintptr_t)s.hook_cell=s.hook_prev;
 s.hook_cell=0;s.gfx.report.reads=2;
}
static void input_hook(void*event){
 s.gfx.report.bytes++;
 if(event&&s.a.lean.event_id&&s.v7.status&&s.a.lean.event_id(event)==0x11013008u){
  uint32_t pl=*(volatile uint32_t*)((uint8_t*)event+12);
  if(pl>=0x1000u){
   uint32_t vec=*(volatile uint32_t*)(uintptr_t)pl;
   if(vec>=0x1000u){
    uint32_t beg=*(volatile uint32_t*)(uintptr_t)vec,end=*(volatile uint32_t*)(uintptr_t)(vec+4u);
    if(end>beg&&end-beg<=32u){
     for(uint32_t it=beg;it<end;it+=4u){
      uint32_t p=*(volatile uint32_t*)(uintptr_t)it;
      if(p<0x1000u)continue;
      if(*(volatile uint32_t*)(uintptr_t)(p+4u)!=6u)continue;
      uint32_t data=*(volatile uint32_t*)(uintptr_t)(p+0x10u),nb=*(volatile uint32_t*)(uintptr_t)(p+0x14u);
      if(nb!=24u||data<0x1000u)break;
      int32_t st=*(volatile int32_t*)(uintptr_t)(data+8u);
      int32_t x=*(volatile int16_t*)(uintptr_t)(data+6u),y=*(volatile int16_t*)(uintptr_t)(data+4u);
      if(st==1){s.hook_down_x=x;s.hook_down_y=y;s.hook_down_ok=1;}
      else if(st==0&&s.hook_down_ok){
       s.hook_down_ok=0;s.gfx.report.dirty++;
       if(x>=72&&x<648&&y>=96&&y<390){
        unsigned col=(unsigned)((x-72)/144),row=(unsigned)((y-96)/98),q=row*4u+col;
        if(col<4u&&row<3u&&q<12u){s.v7_selected=q;v7s_quick_caught(&s.v7,q);}
       }
      }
      break;
     }
    }
   }
  }
 }
 if(s.hook_prev)((void(*)(void*))(uintptr_t)s.hook_prev)(event);
}
'''
d = d.replace(anchor2, hook + anchor2)

# 3) draw uses the v7 selection
old_draw = 'static int draw(void*p,uint32_t row,uint32_t selected,uint32_t state){(void)p;(void)selected;(void)state;if(!s.v7.status)return 0;return v7s_quick_caught(&s.v7,row<12u?row:0u);}'
assert d.count(old_draw) == 1
d = d.replace(old_draw, 'static int draw(void*p,uint32_t row,uint32_t selected,uint32_t state){(void)p;(void)row;(void)selected;(void)state;if(!s.v7.status)return 0;return v7s_quick_caught(&s.v7,s.v7_selected<12u?s.v7_selected:0u);}')

# 4) install at residency
old_res = 's.admission=1;s.r.phase=MP_RESIDENT;'
assert d.count(old_res) == 1
d = d.replace(old_res, 's.admission=1;s.r.phase=MP_RESIDENT;install_input_hook();')

# 5) uninstall on removal
old_rm = 'static void remove_step(void){'
assert d.count(old_rm) == 1
d = d.replace(old_rm, 'static void remove_step(void){uninstall_input_hook();')

open(P, 'wb').write(d.encode('utf-8'))
print('input hook wired (chained, install at residency, uninstall on removal)')
