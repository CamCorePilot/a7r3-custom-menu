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
  /* Locate the startup-owner in this process by dl_iterate_phdr (RTLD_LOCAL
   * dlopen cannot be re-opened), then read its exported 8 KiB report frame.
   * Only a verified Thumb prologue is ever called. */
  extern int dl_iterate_phdr(int(*)(void*,unsigned,void*),void*);
  struct phdr_info{uint32_t addr;const char*name;const void*phdr;uint16_t phnum;};
  static uint32_t frame[2048];
  uint32_t base=0;
  int found=dl_iterate_phdr(find_owner,&base);
  uint32_t fn=base?base+0x13454u:0u;
  uint32_t pro=0;
  if(fn)pro=(uint32_t)(*(volatile uint16_t*)(uintptr_t)fn);
  int rc=-1;
  if(fn&&(pro&0xff00u)==0xb500u)rc=((int(*)(uint32_t*,unsigned))(uintptr_t)(fn|1u))(frame,8192);
  struct md_report*r=&s.diagnostic.report;
  r->aa=base;
  r->aa_vptr=fn;
  r->aa_owned=(uint32_t)rc;
  r->events=pro;
  r->constructed=found;
  r->destroyed=frame[3];
  r->event_exceptions=frame[1952+3];
  r->key_index=frame[1952+2];
  r->requests_before=frame[1952+4];
  r->sequence_base=frame[1952+5];
  r->continued=frame[1952+8];
  r->stock_base=frame[1952+10];
  r->stock_func=frame[1952+16];
  r->stock_base_id=frame[1952+20];
  r->stock_func_id=frame[1952+25];
  if(!schedule())return 2;return cached(out);}'''
d = d[:start] + new + d[end:]

# helper: substring match + phdr callback, placed before diagnostic_request
anchor = 'static int diagnostic_request(uint32_t op,struct mp_report*out){'
assert d.count(anchor) == 1
helper = '''static int has_sub(const char*s,const char*t){if(!s||!t)return 0;for(;*s;s++){const char*a=s,*b=t;while(*a&&*b&&*a==*b){a++;b++;}if(!*b)return 1;}return 0;}
static int find_owner(void*i,unsigned sz,void*d){(void)sz;struct phdr_info_p{uint32_t addr;const char*name;};const struct phdr_info_p*p=i;if(p->name&&has_sub(p->name,"liba7r_startup_full_v14")){*(uint32_t*)d=p->addr;return 1;}return 0;}
'''
d = d.replace(anchor, helper + anchor)
open(P, 'wb').write(d.encode('utf-8'))
print('patched: phdr-based owner lookup + verified report call')
