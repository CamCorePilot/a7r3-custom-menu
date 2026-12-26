# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
start = d.find(' if(op==1&&!s.probe_done){')
end = d.find('if(!schedule())return 2;return cached(out);}', start)
assert start > 0 and end > start
end += len('if(!schedule())return 2;return cached(out);}')
new = ''' if(op==1&&!s.probe_done){
  uint32_t vm=(uint32_t)(uintptr_t)s.a.manager,em=(uint32_t)(uintptr_t)s.a.navigation.event_manager,w[20];
  for(unsigned i=0;i<20;i++)w[i]=0;
  s.a.reader(s.a.reader_context,vm,&w[0],4);s.a.reader(s.a.reader_context,vm+4,&w[1],4);
  s.a.reader(s.a.reader_context,vm+8,&w[2],4);s.a.reader(s.a.reader_context,vm+12,&w[3],4);
  s.a.reader(s.a.reader_context,vm+16,&w[4],4);s.a.reader(s.a.reader_context,vm+20,&w[5],4);
  s.a.reader(s.a.reader_context,vm+24,&w[6],4);s.a.reader(s.a.reader_context,vm+28,&w[7],4);
  s.a.reader(s.a.reader_context,vm+44,&w[8],4);s.a.reader(s.a.reader_context,vm+48,&w[9],4);
  s.a.reader(s.a.reader_context,em,&w[10],4);s.a.reader(s.a.reader_context,em+4,&w[11],4);
  s.a.reader(s.a.reader_context,em+8,&w[12],4);s.a.reader(s.a.reader_context,em+12,&w[13],4);
  s.a.reader(s.a.reader_context,em+0x20,&w[14],4);s.a.reader(s.a.reader_context,em+0x24,&w[15],4);
  s.a.reader(s.a.reader_context,em+0x28,&w[16],4);s.a.reader(s.a.reader_context,em+0x2c,&w[17],4);
  struct md_report*r=&s.diagnostic.report;
  r->aa=w[0];r->aa_vptr=w[1];r->aa_owned=w[2];r->events=w[3];r->constructed=w[4];r->destroyed=w[5];
  r->event_exceptions=w[6];r->key_index=w[7];r->requests_before=w[8];r->sequence_base=w[9];
  r->continued=w[10];r->stock_base=w[11];r->stock_func=w[12];r->stock_base_id=w[13];
  r->stock_func_id=w[14];r->snapshots=w[15];r->restored=w[16];r->final_aa_count=w[17];
  s.stock.attempted=vm;s.stock.returned=em;
  if(!schedule())return 2;return cached(out);}'''
d = d[:start] + new + d[end:]
open(P, 'wb').write(d.encode('utf-8'))
print('op=1 now dumps the view-manager and event-manager windows')
