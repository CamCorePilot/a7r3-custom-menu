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
  /* Bounded scan for the input manager: count@[x] in 1..8, table@[x+0x20] plausible,
   * first table word pointing at read-only object code/data. Read-only. */
  uint32_t em=(uint32_t)(uintptr_t)s.a.navigation.event_manager,hits[4]={0,0,0,0},n=0;
  uint32_t lo=em-0x10000u,hi=em+0x10000u;
  for(uint32_t p=lo;p<hi&&n<4;p+=4){
   uint32_t c=*(volatile uint32_t*)p;
   if(c<1u||c>8u)continue;
   uint32_t t=*(volatile uint32_t*)(p+0x20u);
   if(t<0x10000000u||t>0x38000000u)continue;
   uint32_t e0=*(volatile uint32_t*)t;
   if(e0<0x03000000u||e0>0x30000000u)continue;
   hits[n++]=p;
  }
  struct md_report*r=&s.diagnostic.report;
  r->aa=hits[0];r->aa_vptr=hits[1];r->aa_owned=hits[2];r->events=hits[3];r->opens=n;
  r->constructed=em;
  if(!schedule())return 2;return cached(out);}'''
d = d[:start] + new + d[end:]
open(P, 'wb').write(d.encode('utf-8'))
print('op=1 now scans around the event manager for the input-manager shape')
