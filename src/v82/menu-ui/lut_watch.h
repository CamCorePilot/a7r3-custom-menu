#pragma once
#include <stdint.h>
/* One UI writer and one forked reader. No process-local pointers on this page. */
#define LB_POINTS 405u
#define LB_WEV_N 96u
#define LW_RELAY 0xffffffffu /* interval: the camera copies this table itself, the keeper sets it once */
enum { LB_RUN, LB_STOP, LB_NEUTRAL };
struct lb_wev { uint32_t t_us,dur_us,n,b; };
struct lb_wshare {
 uint32_t stop,started,kicks,shutter,capture,seq,fb_us,words[LB_POINTS];
 uint32_t neutral_done,applied,skipped,head,polls,fb,wr_us;
 struct lb_wev ev[LB_WEV_N];
};
_Static_assert(sizeof(struct lb_wshare)<=4096,"watcher exceeds one page");
#define LW_GET(p) __atomic_load_n((p),__ATOMIC_ACQUIRE)
#define LW_SET(p,v) __atomic_store_n((p),(v),__ATOMIC_RELEASE)

static inline void lw_publish(struct lb_wshare *w,const uint32_t *t,uint32_t interval){
 /* Odd generation = copy in progress. */
 uint32_t seq=__atomic_add_fetch(&w->seq,1u,__ATOMIC_ACQ_REL);
 for(unsigned i=0;i<LB_POINTS;i++)__atomic_store_n(&w->words[i],t[i],__ATOMIC_RELAXED);
 __atomic_store_n(&w->fb_us,interval,__ATOMIC_RELAXED);
 LW_SET(&w->seq,seq+1u);
}
static inline int lw_snapshot(struct lb_wshare *w,uint32_t *dst,uint32_t *interval,uint32_t *seq){
 uint32_t v=LW_GET(&w->seq);
 if(v&1u)return 0;
 for(unsigned i=0;i<LB_POINTS;i++)dst[i]=__atomic_load_n(&w->words[i],__ATOMIC_RELAXED);
 *interval=__atomic_load_n(&w->fb_us,__ATOMIC_RELAXED);
 __atomic_thread_fence(__ATOMIC_ACQUIRE);
 if(__atomic_load_n(&w->seq,__ATOMIC_RELAXED)!=v)return 0;
 *seq=v;
 return 1;
}

/* Child-owned latch. Expired stays cold across any number of timer wraps. */
struct lw_clock { uint32_t hot,since,last,kicks,busy,begin,dropped; };
static inline void lw_wake(struct lw_clock *c,uint32_t now,uint32_t kicks){
 c->hot=1;c->since=now;c->last=now;c->kicks=kicks;
}
static inline int lw_hot(struct lw_clock *c,uint32_t now,uint32_t duration){
 if(c->hot && now-c->since>=duration){c->hot=0;c->last=now;}
 return c->hot!=0;
}
enum lw_event { LW_CLEAR,LW_BUSY,LW_EDGE,LW_TIMEOUT,LW_SKIP };
static inline enum lw_event lw_gate(struct lw_clock *c,uint32_t now,int busy,uint32_t limit){
 if(!c->busy){
  if(!busy){c->dropped=0;return LW_CLEAR;}
  c->busy=1;c->begin=now;c->dropped=0;
 }
 if(!c->dropped && now-c->begin>=limit){
  c->dropped=1;c->busy=busy;c->last=now;
  return LW_TIMEOUT;
 }
 if(busy)return LW_BUSY;
 c->busy=0;
 if(c->dropped){c->last=now;return LW_SKIP;}
 return LW_EDGE;
}
static inline int lw_fallback(const struct lw_clock *c,uint32_t now,uint32_t interval,
                              const struct lb_wshare *w){
 return !c->hot && !c->busy && now-c->last>=interval &&
        !LW_GET(&w->shutter) && !LW_GET(&w->capture) && LW_GET(&w->kicks)==c->kicks;
}
static inline int lw_retired(long pid,long result){
 /* ECHILD includes a child already reaped by the host's SIGCHLD handler. */
 return pid>0 && (result==pid || result==-10);
}
