#pragma once
/* Keep the existing two-byte format. LUT_IO is the raw file syscall adapter. */
#include <stdint.h>
#define LUT_TMP LUT_OPT_PERSIST ".tmp"
static int lut_setting_read(unsigned *opt,unsigned *slot){
 uint8_t b[3];
 long f=LUT_IO(5,(long)LUT_OPT_PERSIST,0x8000,0); /* O_NOFOLLOW */
 if(f<0)return 0;
 long n=LUT_IO(3,f,(long)b,sizeof b);
 if(LUT_IO(6,f,0,0)||n!=2||b[0]>LUT_OPT_CUSTOM||b[1]>1||
    (b[0]!=LUT_OPT_CUSTOM && b[1]))return 0;
 *opt=b[0];*slot=b[1];return 1;
}
static int lut_setting_save(unsigned opt,unsigned slot){
 if(opt>LUT_OPT_CUSTOM||slot>1||(opt!=LUT_OPT_CUSTOM && slot))return 0;
 const uint8_t b[2]={(uint8_t)opt,(uint8_t)slot};
 /* Never truncate the last good file. O_EXCL also refuses stale symlinks. */
 long r=LUT_IO(10,(long)LUT_TMP,0,0);
 if(r && r!=-2)return 0;
 long f=LUT_IO(5,(long)LUT_TMP,0xc1,0644);
 if(f<0)return 0;
 int good=LUT_IO(4,f,(long)b,2)==2 && !LUT_IO(118,f,0,0);
 if(LUT_IO(6,f,0,0))good=0;
 if(!good||LUT_IO(38,(long)LUT_TMP,(long)LUT_OPT_PERSIST,0)){
  LUT_IO(10,(long)LUT_TMP,0,0);return 0;
 }
 long dir=LUT_IO(5,(long)"/setting",0x4000,0); /* ARM O_DIRECTORY */
 if(dir<0)return 0;
 int synced=LUT_IO(118,dir,0,0)==0;
 return !LUT_IO(6,dir,0,0)&&synced;
}
