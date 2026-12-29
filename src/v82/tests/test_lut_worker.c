/* Same code as the ARM library, simulated gate/time, no camera or filesystem. */
#include "lut_watch.h"
#define LB_WATCH_HOT_US 3000000u
#define LB_WATCH_IDLE_US 10000u
#define LB_GATE_WAIT_US 100000u
#define LB_FB_US 2000000u
#define A7_TIMED_BULB
#define A7_TRACE_ENABLE 0
#define A7_LUT_MENU 1
#define mp_trace_f(...) ((void)0)
#define CHECK(x) do{if(!(x))return __LINE__;}while(0)
static struct lb_wshare page,*g_ws;
static long g_ws_pid,reaped;
static unsigned g_ws_tail,g_ws_n,g_ws_failures,g_ws_neutral_error;
static uint32_t g_ws_start,now,mode,step,writes,invalid,forks,wrong_pid;
static uint32_t regfile[2][1024],table[LB_POINTS],neutral[LB_POINTS],last[2];
/* The camera's halfwords from 0x03bcf98a on; [11] and [12] take the address of our table. */
static uint16_t code[13]={0xf8d8,0x3014,0,0,0,0,0,0,0xb1eb,0,0,0xf58b,0xfcb8};
static unsigned flushes;static long g_tb_fd=9;
static int tb_mrd(uint16_t *v,uint32_t pa){*v=code[(pa-0x03bcf98au)/2u];return 0;}
static int tb_mwr(uint16_t v,uint32_t pa){
 unsigned i=(pa-0x03bcf98au)/2u;
 if(i>=11&&(code[0]!=0xf8d8||code[8]!=0xe01d||!flushes))invalid++; /* still executed or in use */
 if(!i&&v==0xf8df&&(code[8]!=0xe01d||code[11]!=0x901c||code[12]!=0x67d5))invalid++;
 code[i]=v;if(i<11)flushes=0;
 return 0;
}
static uint32_t lb_now_us(void){
 if(!mode)return now;
 ++step;now+=10000;
 if(step>2000)LW_SET(&g_ws->stop,LB_STOP);
 if(mode==1){
  if(step==5){table[0]=99;lw_publish(g_ws,table,2000000);}
  if(step==12)LW_SET(&g_ws->stop,LB_NEUTRAL);
 }else if(mode==2){
  regfile[1][0xd40/4]=(step>=5 && step<30);
  if(step==40)LW_SET(&g_ws->stop,LB_STOP);
 }else if(mode==3){
  regfile[0][0xd40/4]=(step>=5 && step<10);
  regfile[1][0xd40/4]=(step>=8 && step<13);
  if(step==23)LW_SET(&g_ws->stop,LB_STOP);
 }else if(mode==4){
  LW_SET(&g_ws->capture,step<600);
  LW_SET(&g_ws->shutter,step>=600 && step<900);
  if(step==950)LW_SET(&g_ws->stop,LB_STOP);
 }else if(mode==5){
  regfile[0][0xd40/4]=1;
  LW_SET(&g_ws->stop,LB_NEUTRAL);
 }else if(mode==6){
  regfile[0][0xd40/4]=0;
  LW_SET(&g_ws->capture,step>=330&&step<345);
  LW_SET(&g_ws->shutter,step>=670&&step<980);
  /* In a capture, half press, full press, release after a long hold: only the half press may write. */
  if(step==340||step==660||step==670||step==980)LW_SET(&g_ws->kicks,g_ws->kicks+1u);
  if(step==990)LW_SET(&g_ws->stop,LB_STOP);
 }else if(mode==7){
  regfile[0][0xd40/4]=step%40==20;
  if(step==100||step==200)LW_SET(&g_ws->kicks,g_ws->kicks+1u);
  if(step==600)LW_SET(&g_ws->stop,LB_STOP);
 }
 return now;
}
static long tsc(long nr,long a,long b,long c){
 (void)a;(void)b;(void)c;
 if(nr==0xf0002)flushes++;
 if(nr==305)return (long)&page;
 if(nr==2){forks++;return 47;}
 if(nr==20||nr==64)return 11;
 return 0;
}
static long tsc6(long n,long a,long b,long c,long d,long e,long f){
 (void)d;(void)e;(void)f;
 if(n==192)return a?a:0x40000000;
 if(c==8)*(uint64_t*)b=0x8000000000007d59u;
 else for(unsigned i=0;i<LB_POINTS;i++)((uint32_t*)b)[i]=page.words[i];
 return c;
}
static long wait4_(long pid,int *s,long flags){
 if(pid!=47||s||flags!=1)wrong_pid++;
 return reaped;
}
static volatile uint32_t *lb_map(unsigned i,unsigned rw){(void)rw;return regfile[i];}
static void lb_write_banks(volatile uint32_t *m,const uint32_t*t){
 if(regfile[0][0xd40/4]||regfile[1][0xd40/4])invalid++;
 if(mode==4&&step>2&&step<900)invalid++;
 if(mode==1&&step>=5&&step<12&&t[0]!=99)invalid++;
 last[m==regfile[1]]=t[0];writes++;
}
static const uint32_t *lb_keep_table(void){return table;}
static const uint32_t *lut_menu_table(unsigned n){(void)n;return neutral;}
static uint32_t lb_fb_for_table(const uint32_t*t){return t[1]?3000000:LB_FB_US;}
#include "lut_worker.inc"
int run_cases(void){
 struct lw_clock clock={0};
 lw_wake(&clock,0xffff0000u,1);
 CHECK(lw_hot(&clock,0xffff0000u+2999999u,3000000));
 CHECK(!lw_hot(&clock,0xffff0000u+3000000u,3000000));
 for(uint32_t sec=4;sec<86400;sec++)CHECK(!lw_hot(&clock,sec*1000000u,3000000));
 CHECK(!lw_retired(0,0)&&!lw_retired(47,-4)&&!lw_retired(47,57)&&lw_retired(47,-10));
 lb_watch_tick();CHECK(forks==1&&g_ws_pid==47);
 CHECK(code[0]==0xf8df&&flushes&&page.fb_us==LW_RELAY);
 table[1]=1;lb_publish(table);CHECK(code[0]==0xf8df&&page.fb_us==LW_RELAY&&page.words[1]); /* brightness as well */
 CHECK(lr_set(0)&&code[0]==0xf8d8&&!invalid);
 code[1]=0;lb_publish(table);CHECK(code[0]==0xf8d8&&page.fb_us==3000000); /* unknown firmware */
 table[1]=0;lb_publish(table);CHECK(code[0]==0xf8d8&&page.fb_us==LB_FB_US);
 CHECK(!lb_stop_watch(LB_NEUTRAL));lb_watch_tick();
 CHECK(forks==1&&page.stop==LB_NEUTRAL);
 CHECK(!lb_stop_watch(LB_STOP)&&page.stop==LB_STOP);
 reaped=47;lb_watch_tick();reaped=0;CHECK(forks==2&&page.stop==LB_RUN);
 now+=2000001u;lb_watch_tick();CHECK(page.stop==LB_STOP&&g_ws_failures==1);
 reaped=47;lb_watch_tick();CHECK(forks==3);
 lb_watch_tick();CHECK(g_ws_failures==2&&forks==3&&!wrong_pid);
 for(mode=1;mode<=7;mode++){
  step=writes=0;page.stop=page.neutral_done=page.skipped=0;
  table[0]=88;lw_publish(&page,table,mode==7?LW_RELAY:mode==6?2000000000u:2000000);
  lb_watch_child(11,neutral);
  CHECK(step<=1000&&!invalid);
  if(mode==7)CHECK(writes==2);
  if(mode==1)CHECK(writes==6&&last[0]==0&&last[1]==0&&page.neutral_done);
  if(mode==2)CHECK(writes==2&&page.skipped==1);
  if(mode==3||mode==4||mode==6)CHECK(writes==4);
  if(mode==5)CHECK(!writes&&!page.neutral_done);
 }
 return 0;
}
#ifndef ARM_TEST
#include <stdio.h>
int main(void){int r=run_cases();printf("LUT worker line=%d, 24h virtual clock, 7 scenarios\n",r);return r;}
#endif
