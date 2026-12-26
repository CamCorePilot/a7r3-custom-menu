#include "lean_view.h"
#if defined(__arm__)
_Static_assert(offsetof(struct a7_lean_view,api)==0x28,"original base extent");
#endif
/* Exact native key IDs are consumed only while this owned View is active. */
static uint32_t current_tid(void){register uint32_t r0 __asm__("r0");register uint32_t r7 __asm__("r7")=224;__asm__ volatile("svc 0":"=r"(r0):"r"(r7):"memory","cc");return r0;}
static uint32_t owner(struct a7_lean_view*v){uint32_t t=current_tid();if(v->report->owner_tid&&v->report->owner_tid!=t)v->report->thread_errors++;return t;}
static void entry(struct a7_lean_view*v){v->report->entry_tid=owner(v);v->report->entry++;mp_trace_f("entry",v->report->entry,(uint32_t)(uintptr_t)v,0);if(mp_view_content_open()&&v->control){mp_page_open(v->control);if(v->control->report.active)v->serial=v->control->report.serial;}   /* a failed first paint must not leave the view without its serial (keys are only owned with it) */mp_trace_f("entry2",v->serial,v->control?v->control->report.active:0,0);mp_trace_banks("entry");}
static void exit_view(struct a7_lean_view*v){owner(v);v->report->exit++;mp_trace_f("exit",v->report->exit,v->serial,0);if(v->control&&v->serial)mp_page_exit(v->control,v->serial);mp_view_content_close();mp_trace_banks("exit");}
static void main_view(struct a7_lean_view*v,int32_t*next,int32_t*action){
 owner(v);v->report->main++;if(next)*next=-10;if(action)*action=-1;
 if(v->base[5]){uint32_t ev=v->api->event_id((void*)(uintptr_t)v->base[5]);v->report->last_event=ev;mp_key_meta(ev,((const uint8_t*)(uintptr_t)v->base[5])[8],((const uint8_t*)(uintptr_t)v->base[5])[9]);if((ev>>24)==0x15u||(ev>>16)==0x1101u)mp_trace("main",ev,v->report->main,0);if(!mp_v7_key(ev)&&v->control)mp_page_event(v->control,v->serial,ev);}
}
static void constructor(struct a7_lean_view*v,int32_t*next){mp_trace_f("ctor",0,0,0);v->report->ctor++;if(next)*next=0;}
static void destructor(struct a7_lean_view*v){mp_trace_f("destr",0,0,0);v->report->closed=1;}
static void action_view(struct a7_lean_view*v,int32_t action){mp_trace("action",(uint32_t)action,0,0);v->report->action++;}
static void nop(struct a7_lean_view*v){(void)v;mp_trace("s6",0,0,0);}
#define ZERO_SLOT(fn,tag) static int fn(struct a7_lean_view*v){(void)v;mp_trace(tag,0,0,0);return 0;}
ZERO_SLOT(z7,"s7") ZERO_SLOT(z17,"s17") ZERO_SLOT(z23,"s23") ZERO_SLOT(z24,"s24") ZERO_SLOT(z26,"s26")
static void*dtor(struct a7_lean_view*v){mp_trace_f("dtor",0,0,0);v->report->dtor_tid=owner(v);v->report->dtor++;v->report->closed=1;return v->api->sony_dtor(v);}
static void*deleting(struct a7_lean_view*v){const struct a7_lean_api*a=v->api;mp_trace_f("delete",(uint32_t)(uintptr_t)v,0,0);v->report->deleting++;dtor(v);a->release(v);return v;}
static int onload(struct a7_lean_view*v){owner(v);mp_trace_f("onload",0,0,0);v->report->onload++;return 55;}
static int onunload(struct a7_lean_view*v){owner(v);mp_trace_f("onunload",0,0,0);v->report->onunload++;return -1;}
static void config(struct a7_lean_view*v,void*c){(void)v;(void)c;mp_trace("cfg",0,0,0);}
static void layer(struct a7_lean_view*v,int n){mp_trace_f("layer",(uint32_t)n,0,0);v->report->layer=n;}
static void changed(struct a7_lean_view*v,int n){(void)v;mp_trace("chg",(uint32_t)n,0,0);}
struct layout {uint32_t family,variant,container;};
static void layout_empty(struct layout*out){for(unsigned i=0;i<6;i++){out[i].family=0x0d5abf77;out[i].variant=0;out[i].container=0x35cc4d2e;}}
static void layout_open(struct a7_lean_view*v,int*a,int*b,struct layout*out,void**animations){(void)a;(void)b;(void)animations;owner(v);mp_trace_f("lopen",0,0,0);v->report->layout_open++;layout_empty(out);}
static void layout_close(struct a7_lean_view*v,int*a,int*b,struct layout*out,void**animations){(void)a;(void)b;(void)animations;owner(v);mp_trace_f("lclose",0,0,0);v->report->layout_close++;layout_empty(out);}
static int excluded(struct a7_lean_view*v,void*e){(void)v;(void)e;mp_trace("s18",0,0,0);return 0;}
static int v7_owns(uint32_t id){uint32_t b=id&~15u,st=id&15u;
 switch(id){case 0x150701dau:case 0x150701dbu:case 0x1507003au:case 0x1507003bu:case 0x1507004au:case 0x1507004bu:case 0x15070191u:case 0x15070192u:return 1;default:break;}
 return(st==1u||st==2u||st==4u)&&(b==0x15010070u||b==0x15010080u||b==0x15010060u||b==0x15010090u||b==0x150100a0u||b==0x15010110u||b==0x15010460u||b==0x150104b0u||b==0x150104c0u||b==0x150104d0u||b==0x150104e0u);}
static uint32_t pass_input(struct a7_lean_view*v,uint32_t id){if(v&&v->report){v->report->action=id;v->report->action++;}uint32_t r=v->control&&v->control->report.active&&v->control->report.serial==v->serial&&v7_owns(id)?id:0x11012005u;if((id&~15u)==0x15010110u||(id&~15u)==0x15010020u)mp_trace_q("pass",id,r,0);else mp_trace("pass",id,r,0);   /* MENU and half-press are always recorded */return r;}
static uint32_t id20(struct a7_lean_view*v,uint32_t id){(void)v;mp_trace("s20",id,0,0);return id;}
static uint32_t id22(struct a7_lean_view*v,uint32_t id){(void)v;mp_trace("s22",id,0,0);return id;}
static uint32_t identity_params(struct a7_lean_view*v,uint32_t id,void*p){(void)p;mp_trace("s21",id,0,0);return pass_input(v,id);}
static void log_event(struct a7_lean_view*v,uint32_t id,const void*e){(void)v;(void)e;mp_trace("lev",id,0,0);}
int a7_lean_construct(struct a7_lean_view*v,const struct a7_lean_api*a,struct a7_lean_report*r,void*m){
 if(!v||!a||!r||!m||!a->sony_ctor||!a->sony_dtor||!a->release||!a->event_id||!a->original_view_typeinfo)return 0;
 for(unsigned i=0;i<sizeof(*v);i++)((unsigned char*)v)[i]=0;
 a->sony_ctor(v,m);v->api=a;v->report=r;
 const uintptr_t f[27]={(uintptr_t)entry,(uintptr_t)exit_view,(uintptr_t)main_view,(uintptr_t)constructor,(uintptr_t)destructor,(uintptr_t)action_view,(uintptr_t)nop,(uintptr_t)z7,(uintptr_t)dtor,(uintptr_t)deleting,(uintptr_t)onload,(uintptr_t)onunload,(uintptr_t)config,(uintptr_t)layer,(uintptr_t)changed,(uintptr_t)layout_open,(uintptr_t)layout_close,(uintptr_t)z17,(uintptr_t)excluded,(uintptr_t)pass_input,(uintptr_t)id20,(uintptr_t)identity_params,(uintptr_t)id22,(uintptr_t)z23,(uintptr_t)z24,(uintptr_t)log_event,(uintptr_t)z26};
 v->table[0]=0;v->table[1]=a->original_view_typeinfo;
 for(unsigned i=0;i<27;i++)v->table[i+2]=f[i];
 v->base[0]=(uint32_t)(uintptr_t)(v->table+2);v->base[7]=0; /* model request false; reserved bytes were zeroed */
 return 1;
}
