# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')

old = '''static int probe_stock_open(void){
 if(s.probe_done)return 1;s.probe_done=1;
 hijack_stock_menu(1);
'''
assert d.count(old) == 1, d.count(old)
new = '''static int push_key(uint32_t id){
 void*ev=s.a.navigation.allocate(16);
 if(!ev){s.page.report.error=120;return 0;}
 for(unsigned i=0;i<16;i++)((uint8_t*)ev)[i]=0;
 s.a.event_ctor(ev,id,4,1);
 int rc=s.a.navigation.push(s.a.navigation.event_manager,ev,1);
 s.page.report.error=100u+(uint32_t)rc;
 if(rc)s.a.navigation.release(ev);
 return !rc;
}
static int probe_stock_open(void){
 if(s.probe_done)return 1;s.probe_done=1;
 hijack_stock_menu(1);
'''
d = d.replace(old, new)

# after the open push, also push one synthetic DOWN key to test delivery
old2 = ''' s.stock.attempted=1;s.stock.returned=s.probe_nav.status;s.stock.exception=s.probe_nav.caught_exception;
 return s.probe_nav.submitted;
}'''
assert d.count(old2) == 1
new2 = ''' s.stock.attempted=1;s.stock.returned=s.probe_nav.status;s.stock.exception=s.probe_nav.caught_exception;
 s.key_probe=push_key(0x15010080u);
 return s.probe_nav.submitted;
}'''
d = d.replace(old2, new2)

anchor = 'struct v7s_context v7;'
assert d.count(anchor) == 1
d = d.replace(anchor, anchor + 'uint32_t key_probe;')
open(P, 'wb').write(d.encode('utf-8'))
print('probe now pushes one synthetic DOWN key (0x15010080) after opening')
