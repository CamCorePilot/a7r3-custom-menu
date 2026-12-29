/* Included by the ARM menu and the register-mock regression harness. */
static unsigned lb_busy(volatile uint32_t **m){
 return (m[0][0xd40/4]&1u)|((m[1][0xd40/4]&1u)<<1);
}
static void lb_watch_child(long ppid,const uint32_t *neutral){
 struct lb_wshare *w=g_ws;
 volatile uint32_t *m[2];
 uint32_t tab[LB_POINTS],interval=0,seq=0,tick=0,ending=0,deadline=0,held=0;
 struct lw_clock c={0};
 tsc(97,0,0,19);
 /* The host's open device files, copied by fork, would keep the camera from changing its USB mode. */
 for(long fd=3;fd<1024;fd++)tsc(6,fd,0,0);
 m[0]=lb_map(0,1);m[1]=lb_map(1,1);
 uint32_t now=lb_now_us();
 lw_wake(&c,now,LW_GET(&w->kicks));
 LW_SET(&w->started,now|1u);
 int pending=1;
 for(;;){
  unsigned stop=LW_GET(&w->stop);
  if(stop==LB_STOP)return;
  if((tick++&15u)==0 && tsc(64,0,0,0)!=ppid)return;
  now=lb_now_us();
  if(stop==LB_NEUTRAL){
   if(!neutral)return;
   if(!ending){ending=1;deadline=now;}
   if(now-deadline>=LB_GATE_WAIT_US)return;
  }
  uint32_t kicks=LW_GET(&w->kicks);
  int relay=interval==LW_RELAY;
  if(relay)c.hot=0;
  else if(kicks!=c.kicks){
   /* Cold polls miss 50 us camera updates: restore once at the press. Not at a release or in a
    * capture: a blind write while the photo is being processed leaves red lines in it. */
   if(!c.hot&&!held)pending=1;
   lw_wake(&c,now,kicks);
  }
  held=LW_GET(&w->shutter)|LW_GET(&w->capture);
  if(!ending && (!interval || seq!=LW_GET(&w->seq))){
   if(!lw_snapshot(w,tab,&interval,&seq)){
    /* A paused publisher must not cause a spin loop. */
    struct{long s,ns;}ts={0,1000000L};tsc(162,(long)&ts,0,0);continue;
   }
   pending=1;
  }
  unsigned busy=lb_busy(m);
  enum lw_event ev=lw_gate(&c,now,busy!=0,LB_GATE_WAIT_US);
  if(relay && ev==LW_EDGE)ev=LW_CLEAR;
  if(ev==LW_TIMEOUT){w->skipped++;pending=0;}
  if(ev==LW_EDGE){
   lw_wake(&c,now,kicks);
#if A7_TRACE_ENABLE
   uint32_t h=LW_GET(&w->head);
   if(h<LB_WEV_N)w->ev[h]=(struct lb_wev){c.begin,now-c.begin,0,0};
   LW_SET(&w->head,h+1u);
#endif
  }
  int hot=lw_hot(&c,now,LB_WATCH_HOT_US);
  int fb=!ending && !pending && (tick&15u)==0 && lw_fallback(&c,now,interval,w);
  if((ev==LW_CLEAR||ev==LW_EDGE) && (ending||pending||ev==LW_EDGE||fb) &&
     LW_GET(&w->stop)==stop && (ending||LW_GET(&w->seq)==seq) &&
     (!fb||lw_fallback(&c,now,interval,w)) && !lb_busy(m)){
   const uint32_t *t=ending?neutral:tab;
   lb_write_banks(m[0],t);
   if(LW_GET(&w->stop)==stop && !lb_busy(m)){
    lb_write_banks(m[1],t);
    if(ending){LW_SET(&w->neutral_done,1u);return;}
    LW_SET(&w->applied,seq);
    c.last=now;pending=0;
#if A7_TRACE_ENABLE
    if(fb)__atomic_fetch_add(&w->fb,1u,__ATOMIC_RELAXED);
    uint32_t elapsed=lb_now_us()-now;
    if(elapsed>LW_GET(&w->wr_us))LW_SET(&w->wr_us,elapsed);
#endif
   }else pending=1;
  }
#if A7_TRACE_ENABLE
  __atomic_fetch_add(&w->polls,1u,__ATOMIC_RELAXED);
#endif
  if(ev==LW_BUSY && !c.dropped)continue;
  if(hot && !c.dropped)tsc(158,0,0,0);
  else{struct{long s,ns;}ts={0,(long)LB_WATCH_IDLE_US*1000L};tsc(162,(long)&ts,0,0);}
 }
}
/* Called on the owner thread. Never wait for or signal an unrelated child.
 * A stop stays latched until wait4 confirms exit, even on an immediate re-enable. */
static int lb_reap(void){
 if(!g_ws_pid)return 1;
 long result=wait4_(g_ws_pid,0,1);
 if(!lw_retired(g_ws_pid,result))return 0;
 if(LW_GET(&g_ws->stop)==LB_RUN)g_ws_failures++;
 if(LW_GET(&g_ws->stop)==LB_NEUTRAL&&!LW_GET(&g_ws->neutral_done))g_ws_neutral_error=30;
 g_ws_pid=0;
 return 1;
}
static int lb_stop_watch(unsigned mode){
 if(lb_reap())return 1;
 if(mode==LB_STOP||LW_GET(&g_ws->stop)==LB_RUN)LW_SET(&g_ws->stop,mode);
 return 0;
}
static unsigned lb_capture_active(void){
#ifdef A7_DOF_SWH
 /* A focus stack also waits for the user and moves the lens; only its captures are off limits. */
 if(gate.state==CG_DOF)return ds_capture_status&&ds_capture_status()!=0;
 return gate.state==CG_EXPOSING||gate.state==CG_RELEASING;
#else
 return 0;
#endif
}
#ifdef A7_TIMED_BULB /* tb_mrd, tb_mwr */
/* The camera copies its own table into the registers for every photo, and a keeper that has to see
 * those 55 us misses some. So let the camera copy ours: its only table writer (av-cam
 * CamCoreLutUpdate, 0x63bcf92c) loads the source address at 63bcf98a, and one halfword makes that a
 * load from the word at 63bcf9a0. The word sits in debug-print code, so the branch at 63bcf99a is
 * made to skip it always. RAM only, gone after a restart. */
#define LR_LOAD 0x03bcf98au /* ldr.w r3,[r8,#0x14] or ldr.w r3,[pc,#0x14] */
#define LR_SKIP 0x03bcf99au /* cbz r3 or b, same target */
#define LR_ADDR 0x03bcf9a0u
#define LR_RAM_END 0x09915000u /* end of the memory Linux owns from boot (memrsv= on its command line) */
static int lr_on;
/* The cores may still hold the old instructions, so use the kernel's cacheflush. It takes user
 * addresses: map that page at the same cache index (address bits 12-15) as the camera's. */
static int lr_sync(void){
 long room=tsc6(192,0,0x10000,0,0x22,-1,0);
 if((unsigned long)room>=(unsigned long)-4095L)return 0;
 long at=room+(((long)LR_LOAD-room)&0xf000);
 int ok=tsc6(192,at,4096,1,0x11,g_tb_fd,LR_LOAD>>12)==at;
 if(ok)tsc(0xf0002,at,at+4096,0);
 tsc(91,room,0x10000,0);
 return ok;
}
/* Where the camera's code sees the shared table, 0 = unknown. Nothing moves this page: no swap, no
 * compaction, and dmm.ko only takes back memory above LR_RAM_END. */
static uint32_t lr_table(void){
 static uint32_t va;
 if(va)return va;
 uint64_t e=0;uint32_t back[LB_POINTS];
 long fd=tsc(5,(long)(uintptr_t)"/proc/self/pagemap",0,0);
 if(fd<0)return 0;
 long n=tsc6(180,fd,(long)(uintptr_t)&e,8,0,(long)(((uintptr_t)g_ws>>12)*8u),0);
 tsc(6,fd,0,0);
 uint32_t pa=((uint32_t)e<<12)+__builtin_offsetof(struct lb_wshare,words);
 if(n!=8||!(e>>63)||pa>=LR_RAM_END)return 0;
 if(tsc6(180,g_tb_fd,(long)(uintptr_t)back,sizeof back,0,(long)pa,0)!=(long)sizeof back)return 0;
 for(unsigned i=0;i<LB_POINTS;i++)if(back[i]!=g_ws->words[i])return 0;
 return va=pa+0x60000000u; /* the kernel's linear map */
}
/* 1 = done. On failure the camera is left with its own table. */
static int lr_set(int on){
 uint16_t op,imm,skip,lo,hi;uint32_t t=0;
 if(!on&&!lr_on)return 1;
 if(tb_mrd(&op,LR_LOAD)||tb_mrd(&imm,LR_LOAD+2u)||tb_mrd(&skip,LR_SKIP)||tb_mrd(&lo,LR_ADDR)||tb_mrd(&hi,LR_ADDR+2u))return 0;
 if((op!=0xf8d8u&&op!=0xf8dfu)||imm!=0x3014u||(skip!=0xb1ebu&&skip!=0xe01du))return 0;
 uint32_t cur=lo|(uint32_t)hi<<16;
 if(on&&!(t=lr_table()))return 0;
 if(op==0xf8dfu){
  if(on&&cur==t){lr_on=1;return 1;}
  if(tb_mwr(0xf8d8u,LR_LOAD)||!lr_sync())return 0;
 }
 lr_on=0;
 if(!on)return 1;
 if(skip!=0xe01du&&(cur!=0xfcb8f58bu||tb_mwr(0xe01du,LR_SKIP)))return 0;
 if(!lr_sync())return 0; /* no core may run the word any more */
 if(tb_mwr((uint16_t)t,LR_ADDR)||tb_mwr((uint16_t)(t>>16),LR_ADDR+2u)||tb_mrd(&skip,LR_SKIP)||tb_mrd(&lo,LR_ADDR)||tb_mrd(&hi,LR_ADDR+2u))return 0;
 if(skip!=0xe01du||(lo|(uint32_t)hi<<16)!=t||tb_mwr(0xf8dfu,LR_LOAD))return 0;
 lr_on=1;
 lr_sync();
 return 1;
}
#else
static int lr_set(int on){return !on;}
#endif
/* The camera copies the film itself, one that changes brightness too: no rewrite can tear a photo then.
 * The keeper only takes over where the camera's code cannot be changed. */
static void lb_publish(const uint32_t *t){
 lw_publish(g_ws,t,LW_RELAY);
 if(lr_set(1))return;
 lr_set(0);
 lw_publish(g_ws,t,lb_fb_for_table(t));
}
static void lb_watch_tick(void){
 if(lb_reap()){
  if(g_ws_failures>=2)return;
  if(!g_ws){
   /* Outlives this process: the camera's code may still be reading the table. */
   long mm=tsc(307,0,4096,0600);
   if(mm>=0)mm=tsc(305,mm,0,0);
   if(!mm || (unsigned long)mm>=(unsigned long)-4095L){g_ws_failures++;return;}
   LW_SET(&g_ws,(struct lb_wshare*)mm);
  }
  g_ws_tail=0;g_ws_n=0;
  g_ws->neutral_done=g_ws->head=g_ws->started=g_ws->polls=g_ws->fb=g_ws->wr_us=g_ws->skipped=0;
  LW_SET(&g_ws->stop,LB_RUN);
  LW_SET(&g_ws->capture,lb_capture_active());
  const uint32_t *kt=lb_keep_table(),*neutral=0;
#ifdef A7_LUT_MENU
  neutral=lut_menu_table(0); /* immutable, already present at fork */
#endif
  lb_publish(kt);
  long pp=tsc(20,0,0,0);
  g_ws_start=lb_now_us();
  long pid=tsc(2,0,0,0);
  if(pid<0){g_ws_failures++;return;}
  if(pid==0){lb_watch_child(pp,neutral);tsc(248,0,0,0);for(;;);}
  g_ws_pid=pid;
  mp_trace_f("lutwk",(uint32_t)pid,g_ws_start,0);
  return;
 }
 if(LW_GET(&g_ws->stop)!=LB_RUN)return;
 LW_SET(&g_ws->capture,lb_capture_active());
 if(!LW_GET(&g_ws->started)&&lb_now_us()-g_ws_start>2000000u){
  g_ws_failures++;LW_SET(&g_ws->stop,LB_STOP);return;
 }
 g_ws_n++;
#if A7_TRACE_ENABLE
 uint32_t wh=LW_GET(&g_ws->head);
 while(g_ws_tail<wh&&g_ws_tail<LB_WEV_N){
  const struct lb_wev *e=&g_ws->ev[g_ws_tail++];
  mp_trace_f("lutwt",e->t_us,e->dur_us,(e->b<<28)|(e->n&0x0fffffffu));
 }
 if(g_ws_n%100u==0)mp_trace_f("lutwh",LW_GET(&g_ws->polls),LW_GET(&g_ws->fb),(wh&0xffffu)|(LW_GET(&g_ws->wr_us)<<16));
#endif
#ifdef LB_WATCH_SELFTEST
 if(g_ws_n==150){uint32_t o[3]={0,0,0};lb_run(lb_child_camsim,0,0,o);mp_trace_f("lutst1",o[0],0,0);}
 if(g_ws_n==170){uint32_t o[3]={0xdead,0xdead,0xdead};lb_run(lb_child_peek,0,0,o);mp_trace_f("lutpk",o[0],o[1],o[2]);}   /* red again (0x28) = the watcher restored it */
#endif
}
