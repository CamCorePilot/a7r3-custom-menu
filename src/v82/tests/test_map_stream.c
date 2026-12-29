#include "map_reader.h"
#include <stdio.h>
#include <assert.h>
#include <string.h>
static struct mp_map_reader r;
static struct a7_menu_maps baseline;
static char data[400000];
static unsigned size,pos,chunk;
static int op(void*c,const char*path){(void)c;(void)path;pos=0;return 7;}
static int rd(void*c,int f,void*b,uint32_t n){
 (void)c;(void)f;
 if(n>chunk)n=chunk;
 if(n>size-pos)n=size-pos;
 memcpy(b,data+pos,n);pos+=n;return n;
}
static int cl(void*c,int f){(void)c;(void)f;return 0;}
static int pr(void*c,uint32_t a,void*b,uint32_t n){(void)c;(void)a;(void)b;(void)n;return -1;}
int main(void){
 r.io=(struct mp_map_io){0,op,rd,cl,pr};
 for(unsigned i=1;i<=3500;i++){
  size+=sprintf(data+size,"%08x-%08x rw-%c 00000000 00:00 0 %s\n",
    i*4096,(i+1)*4096,i%2?'s':'p',i%2?"/dev/ignored":"[heap]");
 }
 assert(a7_menu_parse_maps(data,size,&baseline));
 unsigned cuts[]={251,511,4095,4096,8191,16384};
 for(unsigned i=0;i<sizeof cuts/sizeof cuts[0];i++){
  chunk=cuts[i];assert(mp_maps_refresh(&r)&&r.valid);
  assert(r.bytes==size&&!memcmp(&baseline,&r.active,sizeof baseline));
 }
 data[size-1]=' ';assert(!mp_maps_refresh(&r)&&!r.valid);
 data[size-1]='\n';chunk=size;
 memcpy(data+size,data,48);size+=48;
 assert(!mp_maps_refresh(&r)&&!r.valid);
 /* Split between lines, including a rejected mapping that still anchors order. */
 const char bad[]="00003000-00004000 rw-s 00000000 00:00 0 /dev/ignored\n";
 chunk=sizeof bad-1;
 memcpy(data,bad,chunk);size=chunk+sprintf(data+chunk,"00001000-00002000 rw-p 00000000 00:00 0 [heap]\n");
 assert(!mp_maps_refresh(&r)&&!r.valid);
 size=0;chunk=4096;
 for(unsigned i=1;i<=4000;i++)
  size+=sprintf(data+size,"%08x-%08x rw-s 00000000 00:00 0 /dev/ignored/very/long/path/to/device\n",i*4096,(i+1)*4096);
 assert(size>A7_MENU_MAP_TEXT_MAX&&!mp_maps_refresh(&r)&&!r.valid&&r.error==5);
 puts("3500 lines across 6 chunk sizes, malformed tail, ordering and size limits");
}
