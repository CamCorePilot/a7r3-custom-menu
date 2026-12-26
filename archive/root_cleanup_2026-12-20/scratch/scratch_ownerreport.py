# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
start = d.find(' if(op==1&&!s.probe_done){')
assert start > 0
tail = 'if(!schedule())return 2;return cached(out);}'
end = d.find(tail, start)
assert end > start
end += len(tail)
new = ''' if(op==1&&!s.probe_done){
  /* Read the startup-owner's published 8 KiB frame through its exported
   * A7R_Lifecycle_Report (RTLD_NOLOAD: never loads, never initialises). */
  extern void*dlopen(const char*,int);extern void*dlsym(void*,const char*);
  static uint32_t frame[2048];
  void*h=dlopen("/usr/lib/liba7r_startup_full_v14.so",4);
  int(*rep)(uint32_t*,unsigned)=0;
  if(h)rep=(int(*)(uint32_t*,unsigned))dlsym(h,"A7R_Lifecycle_Report");
  int rc=rep?rep(frame,8192):-1;
  struct md_report*r=&s.diagnostic.report;
  r->aa=h?1u:0u;
  r->aa_vptr=(uint32_t)(uintptr_t)rep;
  r->aa_owned=(uint32_t)rc;
  r->events=frame[3];        /* owner phase */
  r->constructed=frame[4];   /* owner error */
  r->destroyed=frame[8];     /* owner ready */
  r->event_exceptions=frame[1952+3];  /* tl.stage */
  r->key_index=frame[1952+2];         /* tl.attempted */
  r->requests_before=frame[1952+4];   /* tl.ui_tid */
  r->sequence_base=frame[1952+5];     /* tl.entered */
  r->continued=frame[1952+8];         /* tl.entry_result */
  r->stock_base=frame[1952+10];       /* tl.attempts */
  r->stock_func=frame[1952+16];       /* tl.verify_calls */
  r->stock_base_id=frame[1952+20];    /* tl.activation */
  r->stock_func_id=frame[1952+25];    /* tl.known_core */
  if(!schedule())return 2;return cached(out);}'''
d = d[:start] + new + d[end:]
open(P, 'wb').write(d.encode('utf-8'))
print('op=1 now reads the owner frame through A7R_Lifecycle_Report')
