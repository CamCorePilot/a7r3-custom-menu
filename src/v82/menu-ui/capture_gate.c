#include "capture_gate.h"
int cg_next(struct capture_gate*g){
 uint32_t serial;
 if(g->state!=CG_DOF)return DN_STATE;
 if(!g->named)return DN_OK;
 if(g->shot==UINT32_MAX)return DN_RANGE;
 int rc=dof_menu_shot(g->shot+1,&serial);
 if(!rc)g->shot++;
 return rc;
}
int cg_pending(struct capture_gate*g){
 uint32_t a,b,c;
 if(!g->named)return 0;
 dof_menu_progress(&a,&b,&c);
 return c!=0;
}
int cg_end(struct capture_gate*g,int abort){
 if(g->state!=CG_DOF)return DN_STATE;
 int rc=0;
 if(g->named){
  if(!abort&&cg_pending(g))return DN_BUSY;
  rc=abort?dof_menu_flow_abort(dof_menu_txn()):dof_menu_flow_stop(dof_menu_txn());
 }
 g->named=0;g->state=CG_IDLE;
 return rc;
}
int cg_begin(struct capture_gate*g){
 if(g->state!=CG_IDLE)return DN_BUSY;
 if(dof_menu_mode()){
  int rc=dof_menu_flow_start(1);
  if(rc)return rc;
  g->named=1;
 }
 g->state=CG_DOF;
 int rc=cg_next(g); /* reserve center BEFORE physical shutter */
 if(rc)cg_end(g,1);
 return rc;
}
/* No camera backend is registered until physical release and feedback
   have been tested. A failed release retains ownership and is retried. */
int cg_arm(struct capture_gate*g,const struct timed_ops*o,unsigned sec){
 if(g->state!=CG_IDLE)return DN_BUSY;
 if(!sec||sec>600)return DN_RANGE;
 if(!o||!o->bulb_ready||!o->hold||!o->release||!o->released)return DN_NOBACKEND;
 if(o->bulb_ready()!=1)return DN_STATE;
 g->duration=sec*1000u;g->ops=o;g->rel_started=0;g->rel_last_release=0;g->state=CG_ARMED;
 return DN_OK;
}
int cg_poll(struct capture_gate*g,uint32_t now,int cancel){
 if(g->state==CG_ARMED&&cancel)g->state=CG_IDLE;
 if(g->state==CG_EXPOSING&&(cancel||now-g->started>=g->duration||
    g->ops->bulb_ready()!=1)){g->state=CG_RELEASING;g->rel_started=now;g->rel_last_release=now;(void)g->ops->release();}
 if(g->state==CG_RELEASING){
  if((uint32_t)(now-g->rel_last_release)>=200u){(void)g->ops->release();g->rel_last_release=now;}
  int feedback=g->ops->released();
  if(feedback==1){g->state=CG_IDLE;return DN_OK;}
  /* Long-exposure NR can take another exposure interval. Bound the
     grace by the actual hold (including early cancel) and requested time.
     Unknown/busy feedback still uses the original 3 s watchdog. */
  uint32_t limit=CG_RELEASE_TIMEOUT_MS;
  if(feedback==CG_PROCESSING&&!cancel){
   uint32_t held=g->rel_started-g->started;
   limit+=held<g->duration?held:g->duration;
  }
  if((uint32_t)(now-g->rel_started)>=limit){g->state=CG_IDLE;return CG_ETIMEOUT;}
  return DN_BUSY;
 }
 return DN_OK;
}
int cg_press(struct capture_gate*g,uint32_t now){
 if(g->state==CG_EXPOSING)return cg_poll(g,now,1);
 if(g->state!=CG_ARMED)return DN_STATE;
 if(g->ops->bulb_ready()!=1){g->state=CG_IDLE;return DN_STATE;}
 g->started=now;g->state=CG_EXPOSING;
 if(g->ops->hold()){cg_poll(g,now,1);return DN_INTERNAL;}
 return DN_OK;
}
