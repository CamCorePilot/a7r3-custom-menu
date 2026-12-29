#define _GNU_SOURCE
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#define LUT_OPT_CUSTOM 6u
#define LUT_OPT_PERSIST "choice"
static int fail,dirfd=-1;
static long io(long nr,long a,long b,long c){
 switch(nr){
 case 5:
  if(b==0x8000)return open((char*)a,O_RDONLY|O_NOFOLLOW);
  if(b==0x4000){
   assert(!strcmp((char*)a,"/setting"));
   return dirfd=fail==6?-1:open(".",O_DIRECTORY|O_RDONLY);
  }
  assert(b==0xc1);return fail==1?-1:open((char*)a,O_CREAT|O_EXCL|O_WRONLY,c);
 case 3:return read(a,(void*)b,c);
 case 4:return write(a,(void*)b,fail==2?1:c);
 case 6:{int r=close(a);if(a==dirfd)dirfd=-1;return fail==4?-1:r;}
 case 10:return unlink((char*)a)?-2:0;
 case 38:return fail==5?-1:rename((char*)a,(char*)b);
 case 118:return (a==dirfd?fail==7:fail==3)?-1:fsync(a);
 default:abort();
 }
}
#define LUT_IO io
#include "lut_setting.h"
static void data(const char *path,const char *buf,int n){
 int f=open(path,O_WRONLY|O_CREAT|O_TRUNC,0600);assert(f>=0);
 assert(write(f,buf,n)==n);assert(!close(f));
}
int main(void){
 char tmp[]="/tmp/lut-save-XXXXXX";assert(mkdtemp(tmp)&&!chdir(tmp));
 unsigned o=0,s=0;
 assert(!lut_setting_read(&o,&s));
 for(int i=1;i<=7;i++){
  assert(lut_setting_save(2,0));
  data(LUT_TMP,"x",1); /* interrupted previous attempt */
  fail=i;assert(!lut_setting_save(6,1));fail=0;
  assert(lut_setting_read(&o,&s));
  assert(i<6?(o==2&&!s):(o==6&&s==1)); /* directory failure follows rename */
  assert(access(LUT_TMP,F_OK));
 }
 for(unsigned i=0;i<=6;i++){
  assert(lut_setting_save(i,i==6)&&lut_setting_read(&o,&s)&&o==i&&s==(i==6));
 }
 assert(!lut_setting_save(7,0)&&!lut_setting_save(2,1));
 data("choice","\006",1);assert(!lut_setting_read(&o,&s));
 data("choice","\006\001x",3);assert(!lut_setting_read(&o,&s));
 data("choice","\006\002",2);assert(!lut_setting_read(&o,&s));
 data("choice","\007\000",2);assert(!lut_setting_read(&o,&s));
 data("choice","\002\001",2);assert(!lut_setting_read(&o,&s));
 assert(!unlink("choice")&&!chdir("/")&&!rmdir(tmp));
 puts("LUT persistence: 7 injected failures, 7 choices, invalid and interrupted files");
}
