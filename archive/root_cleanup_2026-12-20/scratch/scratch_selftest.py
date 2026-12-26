P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
start = d.find('static int probe_stock_open(void){')
end = d.find('\n}', start)
assert start > 0 and end > start
old = d[start:end + 2]
new = '''static int probe_stock_open(void){
 if(s.probe_done)return 1;s.probe_done=1;
 /* Self-test only: run the exact page-creation sequence with the manager this
  * module captured, without touching the stock open path or the registry. */
 uint32_t g=a7_gfx_prepare(&s.gfx,&s.a.graphics,s.r.owner);
 s.page.report.error=g;s.page.report.serial=0;
 if(!g)return 0;
 struct a7_lean_view*v=s.a.record_allocate(1,sizeof(*v));
 if(!v){s.page.report.serial=2;return 0;}
 for(unsigned i=0;i<sizeof s.view;i++)((uint8_t*)&s.view)[i]=0;
 s.view.owner_tid=s.r.owner;s.view_api=s.a.lean;s.view_api.release=own_free;
 if(!a7_lean_construct(v,&s.view_api,&s.view,s.vm)){s.a.record_release(v);s.page.report.serial=3;return 0;}
 v->graphics=&s.gfx;v->control=&s.page;s.page.report.serial=4;
 return 1;
}'''
d = d[:start] + new + d[end + 2:]
# never hijack the stock node in this experiment
d = d.replace(' if(s.probe_done)return 1;s.probe_done=1;hijack_stock_menu();',
              ' if(s.probe_done)return 1;s.probe_done=1;')
open(P, 'wb').write(d.encode('utf-8'))
print('probe rewritten as safe self-test')
