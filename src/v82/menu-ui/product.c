#include "product.h"
#include "v7_screen.h"
#include "menu_power.h"
#include "v7_menu_data.h"
#include "quick_edit.h"
#include "audio_menu.h"
#ifdef A7_LUT_PROBE
#include "lut_probe.h"
#endif
#if defined(A7_LUT_BLIND) || defined(A7_LUT_MENU)
#include "lut_blind.h"
#endif
#ifdef A7_LUT_MENU
#define LUT_OPT_CUSTOM 6u   /* 0=原厂, 1=柯达Portra, 2=富士Provia, 3=富士Velvia, 4=富士3513, 5=柯达2383, 6=自定义 */
static uint32_t lut_item(void);   /* defined with the LUT machinery below; the option commit hook is above it */
static unsigned lb_menu_set(unsigned opt);
#endif
#ifdef A7_WIFI5G
#include "wifi5g.h"
#include "wifi5g_persist.h"
static uint32_t w5g_item(void);
static unsigned w5g_menu_set(unsigned opt);
static void w5g_boot_tick(void);
static struct w5g_state g_w5g;
static unsigned w5g_boot_done, w5g_poll_div;
static uint32_t w5g_saved=0xffffffffu;   /* 上次成功持久化的值; 与生效值分开跟踪 */
#endif
#ifdef A7_BULB14
#include "bulb14.h"
static uint32_t b14_item(void);
static unsigned b14_menu_set(unsigned opt);
static void b14_boot_tick(void);
#endif
#ifdef A7_DOF_CAMNAME
#include "dof_cam_source.h"
static uint32_t nm_item(void);
static unsigned nm_menu_set(unsigned opt);
#endif
#if defined(A7_TIMED_BULB) && !defined(A7_DOF_SWH)
#undef A7_TIMED_BULB   /* tb_hold/tb_release need ds_key/DS_KEY_S1/S2 from A7_DOF_SWH */
#endif
#ifdef A7_TIMED_BULB
#include "timed_bulb.h"
static uint32_t tb_item(void);
static uint32_t tb_sec_item(void);
static unsigned tb_menu_set(unsigned opt);
static void tb_tick(void);
static void tb_hook_poll(void);
#ifdef LB_WATCH
static int lb_is_on(void);
#endif
static unsigned tb_msg_ticks;
static const char *tb_msg_text;
#endif
static uint32_t aud_item(void);
static unsigned aud_display_val(void);
static unsigned aud_menu_set(unsigned opt);
static void aud_poll(void);
static uint32_t aud_last_rc;
static unsigned aud_msg_ticks;
static struct aud_menu g_aud_menu;
#ifdef A7_DOF_PROBE
static void dof_probe_start(void);
static void dof_probe_tick(void);
#endif
#ifdef A7_NET_LOG
static void netlog_start(void);
#endif
#ifdef A7_MWF_PROBE
static void mwf_probe_tick(void);
#endif
#include "option_pick.h"
static struct{struct lp_control power;uint32_t power_bound,power_ui_epoch,power_wake_epoch,power_work_epoch,power_work_phase,power_ticks;struct mp_native_api a;struct mp_report r;struct mp_audio_native backend;struct mat_context audio;struct mp_page page;struct mpr_context route;struct a7_gfx_context gfx;struct a7_lean_report view;struct a7_lean_api view_api;struct a7_menu_snapshot snapshot;struct mp_stock_result stock;struct md_context diagnostic;uint32_t diagnostic_requested;
 void*reference,*queued,*current;uint32_t initialized,admission,vm,aa,aa_vptr,inside_timer,stop_requested,close_submitted,remove_ticks,drained,host_busy;uint32_t probe_open,probe_done;struct a7_navigation_result probe_nav;uint32_t auto_ticks,auto_done;uint32_t readonly_check;struct v7s_context v7;uint32_t key_probe;uint32_t boot_marked;uint32_t repatch;uint32_t stock_orig_mod,stock_orig_fac,stock_gate_until,stock_pg_n0,live_div,qe_mode,qe_cell,qe_item,qe_reset_arm,lp_ticks,lp_fired;uint32_t zombie[4],tp_n,gone_n,view_id,obs_n,ms_ready,ms_have,ms_pos_fn,ms_n,ms_state_fn,ms_down,lo_base,tp_last,tp_forced,tick_div,evf_active,hook_down_q,hook_down_sel,pm_state,pm_obj,pm_pend,pm_pend_item,pm_pend_cand,pm_wait,pm_hint_item,pm_hint,draw_fail,pm_mine,el_hooked,pm_base,key_meta,key_dest,key_cat;int32_t ms_x,ms_y;
uint32_t hook_cell,hook_prev,hook_down_x,hook_down_y,hook_down_ok,v7_selected;uint32_t cache_seq;struct mp_report cache;
} s;
static uint32_t syscall0(uint32_t n){register uint32_t r0 __asm__("r0");register uint32_t r7 __asm__("r7")=n;__asm__ volatile("svc 0":"=r"(r0):"r"(r7):"memory","cc");return r0;}
static uint32_t tid(void*p){(void)p;return syscall0(224);}static void*mutex(void){return(uint8_t*)s.a.manager+8;}static void*head(void){return(uint8_t*)s.a.manager+4;}
static int eq(const char*a,const char*b){for(unsigned i=0;i<96;i++){if(a[i]!=b[i])return 0;if(!a[i])return 1;}return 0;}
/* ---- flight recorder: appends lines to /tmp/a7r_trace.txt (persistent vfat); per-(tag,a) rate limit unless forced ---- */
static long tsc(long n,long a,long b,long c){register long r0 __asm__("r0")=a;register long r1 __asm__("r1")=b;register long r2 __asm__("r2")=c;register long r7 __asm__("r7")=n;__asm__ volatile("svc 0":"+r"(r0):"r"(r0),"r"(r1),"r"(r2),"r"(r7):"memory","cc");return r0;}
static struct{uint32_t key[160],cnt[160],lines,opened,hb,last_state,last_cell,over;uint8_t lock;}tr;
static void tr_hex(char**p,uint32_t v){static const char H[]="0123456789abcdef";for(int i=28;i>=0;i-=4)*(*p)++=H[(v>>i)&15];}
static void tr_dec(char**p,uint32_t v){char t[10];int n=0;do{t[n++]=(char)('0'+v%10u);v/=10u;}while(v&&n<10);while(n)*(*p)++=t[--n];}
static void tr_line(const char*tag,uint32_t a,uint32_t b,uint32_t c,uint32_t n,int sync){
 struct{int32_t sec,nsec;}ts={0,0};tsc(263,1,(long)(uintptr_t)&ts,0);
 char buf[112],*p=buf;uint32_t ms=(uint32_t)ts.nsec/1000000u;
 tr_dec(&p,(uint32_t)ts.sec);*p++='.';*p++=(char)('0'+ms/100u);*p++=(char)('0'+(ms/10u)%10u);*p++=(char)('0'+ms%10u);*p++=' ';
 for(unsigned i=0;tag[i]&&i<10;i++)*p++=tag[i];*p++=' ';tr_hex(&p,a);*p++=' ';tr_hex(&p,b);*p++=' ';tr_hex(&p,c);*p++=' ';*p++='#';tr_dec(&p,n);*p++=' ';*p++='t';tr_dec(&p,syscall0(224));*p++='\n';
 long fd=tsc(5,(long)(uintptr_t)"/tmp/a7r_trace.txt",0x441,0644);   /* O_WRONLY|O_CREAT|O_APPEND */
 if(fd<0)return;
 if(!tr.opened){
  tr.opened=1;
  if(tsc(19,fd,0,2)>150000){   /* keep bounded across boots: rotate old trace instead of truncating */
   tsc(6,fd,0,0);
   tsc(10,(long)(uintptr_t)"/tmp/a7r_trace.1.txt",0,0);
   tsc(38,(long)(uintptr_t)"/tmp/a7r_trace.txt",(long)(uintptr_t)"/tmp/a7r_trace.1.txt",0);
   fd=tsc(5,(long)(uintptr_t)"/tmp/a7r_trace.txt",0x441,0644);
   if(fd<0)return;
  }
 }
 tsc(4,fd,(long)(uintptr_t)buf,(long)(p-buf));if(sync)tsc(118,fd,0,0);tsc(6,fd,0,0);
}
#ifndef A7_TRACE_ENABLE
#define A7_TRACE_ENABLE 0   /* 日常自用默认关：避免同步 open/write/fsync 写 /dev/nflasha10(vfat) 造成 UI 抖动与闪存磨损；排查时加 --define A7_TRACE_ENABLE=1 */
#endif
#ifdef LB_WATCH
static void lb_watch_kick(void);
static void lb_shutter(unsigned held);
static void lb_fault_stop(void);
#else
#define lb_watch_kick() ((void)0)
#define lb_shutter(x) ((void)0)
#define lb_fault_stop() ((void)0)
#endif
static void tr_do(const char*tag,uint32_t a,uint32_t b,uint32_t c,int force){   /* force: 0 limited, 1 always+fsync, 2 always */
#if !A7_TRACE_ENABLE
 (void)tag;(void)a;(void)b;(void)c;(void)force;return;
#else
 if(tr.lines>=3000||__atomic_test_and_set(&tr.lock,__ATOMIC_ACQUIRE))return;
 uint32_t k=a*2654435761u;for(const char*q=tag;*q;q++)k=k*31u+(uint8_t)*q;if(!k)k=1;
 unsigned idx=160;for(unsigned i=0;i<160;i++)if(tr.key[i]==k){idx=i;break;}
 if(idx==160)for(unsigned i=0;i<160;i++)if(!tr.key[i]){tr.key[i]=k;idx=i;break;}
 uint32_t n=idx<160?++tr.cnt[idx]:++tr.over;   /* table full: unseen keys are logged every 64th call */
 if(force||(idx<160?(n<=3u||(n&255u)==0):(n&63u)==0)){tr.lines++;tr_line(tag,a,b,c,n,force==1);}
 __atomic_clear(&tr.lock,__ATOMIC_RELEASE);
#endif
}
void mp_trace(const char*tag,uint32_t a,uint32_t b,uint32_t c){tr_do(tag,a,b,c,0);}
void mp_trace_f(const char*tag,uint32_t a,uint32_t b,uint32_t c){tr_do(tag,a,b,c,1);}
void mp_trace_q(const char*tag,uint32_t a,uint32_t b,uint32_t c){tr_do(tag,a,b,c,2);}
static void s1_exit(void);
static int hijack_stock_menu(int apply);
static uint32_t banks_count(void){   /* non-empty view-manager slots, both banks */
 uint32_t vm=0,m[10],sl[4],n=0;if(!s.a.reader||!s.a.view_manager_global||!s.a.reader(0,s.a.view_manager_global,&vm,4)||vm<0x1000u||!s.a.reader(0,vm,m,40))return 0;
 for(unsigned b=0;b<2;b++){if(m[8+b]<0x1000u)continue;for(unsigned i=0;i<39;i++){if(!s.a.reader(0,m[8+b]+i*16u,sl,16))break;if(!sl[0]&&!sl[1]&&sl[2]==0xffffffffu&&!sl[3])continue;n++;}}
 return n;}
static int stock_page_up(void){   /* a stock page opened by v7_open_page is above our view: the touch frames are its, not ours (they reach our hook as well) */
 if(!s.stock_pg_n0)return 0;
 if(banks_count()>s.stock_pg_n0)return 1;
 s.stock_pg_n0=0;return 0;}
static uint32_t now_s(void){struct{int32_t sec,nsec;}ts={0,0};tsc(263,1,(long)(uintptr_t)&ts,0);return (uint32_t)ts.sec;}
void mp_trace_banks(const char*why){   /* non-empty view-manager slots, both banks: (bank<<16|slot, object, id) */
 uint32_t vm=0,m[10],sl[4];
 if(!s.a.reader||!s.a.view_manager_global||!s.a.reader(0,s.a.view_manager_global,&vm,4)||vm<0x1000u||!s.a.reader(0,vm,m,40))return;
 for(unsigned b=0;b<2;b++){if(m[8+b]<0x1000u)continue;for(unsigned i=0;i<39;i++){if(!s.a.reader(0,m[8+b]+i*16u,sl,16))break;if(!sl[0]&&!sl[1]&&sl[2]==0xffffffffu&&!sl[3])continue;tr_do(why,(b<<16)|i,sl[1],sl[2],2);}}
}
static void input_hook(void*event);
static void publish(void){s.r.reference=s.reference!=0;s.r.queued=s.queued!=0;s.r.backend_guard=s.backend.guard!=0;s.r.route=s.route.report;s.r.page=s.page.report;s.r.audio=s.audio.report;s.r.graphics=s.gfx.report;s.r.view=s.view;s.r.stock=s.stock;s.r.diagnostic=s.diagnostic.report;s.r.stop_requested=__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE);
 __atomic_add_fetch(&s.cache_seq,1,__ATOMIC_ACQ_REL);uint32_t*d=(void*)&s.cache;const uint32_t*p=(const void*)&s.r;for(unsigned i=0;i<sizeof(s.r)/4;i++)__atomic_store_n(d+i,p[i],__ATOMIC_RELAXED);__atomic_add_fetch(&s.cache_seq,1,__ATOMIC_RELEASE);
}
static int cached(struct mp_report*out){if(!out)return 3;for(unsigned attempt=0;attempt<3;attempt++){uint32_t a=__atomic_load_n(&s.cache_seq,__ATOMIC_ACQUIRE);if(a&1)continue;uint32_t*d=(void*)out;const uint32_t*p=(const void*)&s.cache;for(unsigned i=0;i<sizeof(*out)/4;i++)d[i]=__atomic_load_n(p+i,__ATOMIC_RELAXED);if(a==__atomic_load_n(&s.cache_seq,__ATOMIC_ACQUIRE))return 0;}return 2;}
static int take(void){a7_menu_take_snapshot(s.a.reader,s.a.reader_context,s.a.view_manager_global,s.a.view_registry_singleton,0xffc,&s.snapshot);return s.snapshot.status==0&&s.snapshot.version==1&&s.snapshot.configured_slots==39&&s.snapshot.registry_is_singleton;}
static int registry_ours(void){return s.snapshot.selected_count==1&&eq(s.snapshot.selected_module,MP_CORE_PATH)&&eq(s.snapshot.selected_factory,MP_FACTORY_NAME)&&(!s.r.registry_node||s.snapshot.selected_node==s.r.registry_node);}
static unsigned count(uint32_t id){unsigned n=0;for(unsigned i=0;i<s.snapshot.active_count;i++)if(s.snapshot.active[i].id==id)n++;return n;}
static int aa_current(void){uint32_t aa=0,vp=0,banks=0,n=0;for(unsigned i=0;i<s.snapshot.active_count;i++){const struct a7_menu_view*v=&s.snapshot.active[i];if(v->id!=0xaa)continue;if(v->bank>1||v->index!=19||!v->view||!v->registry_matches||!eq(v->factory,"ViewSettingMenuToInstance")||!eq(v->module,"viewUnified2.so")||(n&&(v->view!=aa||v->vptr!=vp)))return 0;aa=v->view;vp=v->vptr;banks|=1u<<v->bank;n++;}if(n!=2||banks!=3)return 0;s.aa=aa;s.aa_vptr=vp;return 1;}
static int row_clear(void){uint32_t m[10],row[39],slot[4],mode;
 if(!s.a.reader(0,s.a.view_mode_word,&mode,4)||mode||!s.a.reader(0,s.vm,m,40)||m[0]!=39||m[2]!=s.a.view_registry_singleton||!m[3]||m[3]>0xffffffffu-(56*39*4))return 0;
 if(!s.a.reader(0,m[3]+55*39*4,row,104)||!s.a.reader(0,m[3]+55*39*4+104,row+26,52))return 0;
 const int32_t expected[39]={-4,-4,-4,-4,-4,-4,-4,-4,-4,-2,-4,-4,-2,-2,-2,-2,-2,-4,-4,-4,-2,-2,-2,-2,-3,-2,-2,-4,-2,-2,-2,-2,-4,-2,-2,-2,-4,-4,-2};
 for(unsigned i=0;i<39;i++)if(row[i]!=(uint32_t)expected[i])return 0;
 for(unsigned b=0;b<2;b++){if(!m[8+b]||m[8+b]>0xffffffffu-39*16)return 0;for(unsigned i=0;i<39;i++)if(expected[i]==-2||i==24){if(!s.a.reader(0,m[8+b]+i*16,slot,16))return 0;if(!slot[0]&&!slot[1]&&slot[2]==0xffffffffu&&!slot[3])continue;int pb=0;if(i==13&&slot[2]==175)for(unsigned k=0;k<s.snapshot.active_count;k++){const struct a7_menu_view*v=&s.snapshot.active[k];if(v->bank==b&&v->index==13&&v->id==175&&v->view==slot[1]&&v->registry_matches&&eq(v->factory,"ViewSinglePbToInstance"))pb=1;}if(!pb)return 0;}}
 return 1;
}
static int own_live(void){uint32_t vm,m[10],slot[4],vp;if(!s.r.view_live||!s.r.object||!s.a.reader(0,s.a.view_manager_global,&vm,4)||vm!=s.vm||!s.a.reader(0,vm,m,40))return 0;for(unsigned b=0;b<2;b++){if(!m[8+b]||m[8+b]>0xffffffffu-39*16||!s.a.reader(0,m[8+b]+24*16,slot,16)||slot[1]!=s.r.object||(slot[2]!=0xffc&&slot[2]!=0xaa))return 0;}return s.a.reader(0,s.r.object,&vp,4)&&vp==s.r.vptr;}
static void hold(uint32_t error){lb_fault_stop();mp_trace_f("hold",error,s.r.phase,s.r.view_live);lp_fault(&s.power,error);s.r.phase=MP_HOLD_PINNED;s.r.error=error;s.admission=0;}
static void uninstall_input_hook(void);
static int install_input_hook(void);
static int schedule(void);
static void qe_texts(void);
static int draw(void*p,uint32_t row,uint32_t selected,uint32_t state){(void)p;qe_texts();return a7_gfx_update_caught(&s.gfx,s.v7_selected<12u?s.v7_selected:row,selected,state);}
static int close_page(void*p){(void)p;struct a7_navigation_result r={0};a7_navigation_target(&s.a.navigation,1,s.view_id?s.view_id:0xffc,0,&r);mp_trace_f("close",r.status,r.submitted,r.target_view);if(r.caught_exception){hold(31);return 0;}if(r.submitted)s.close_submitted=1;return r.submitted;}
static int stock_page(void*p){(void)p;if(!s.a.refresh()||!own_live()||!mpr_factory_context(&s.route,s.aa))return 0;int ok=mp_stock_open_caught(s.a.stock_open,&s.stock);if(!ok)hold(32);return ok;}
static void own_free(void*p){
 for(unsigned i=0;i<4;i++)if(s.zombie[i]&&(uintptr_t)p==s.zombie[i]){s.zombie[i]=0;mp_trace_f("zfree",(uint32_t)(uintptr_t)p,0,0);s.a.record_release(p);return;}
 mp_trace_f("free",(uint32_t)(uintptr_t)p,(uint32_t)s.r.object,tid(0));
 if((uintptr_t)p!=s.r.object||tid(0)!=s.r.owner){hold(33);return;}s.r.view_live=0;s.r.object=s.r.vptr=0;s.a.record_release(p);}
/* The framework dropped our view from its slots without running the destructor (was hold(56) and needed a cold boot): stop drawing,
 * keep the object alive (never freed here, so no dangling pointer) and re-arm the factory for the next MENU. */
static void soft_detach(void){
 mp_trace_f("gone",(uint32_t)s.r.object,s.page.report.serial,s.page.report.active);mp_trace_banks("gone");
 mp_view_content_close();mp_page_exit(&s.page,s.page.report.serial);
 for(unsigned i=0;i<4;i++)if(!s.zombie[i]){s.zombie[i]=(uint32_t)s.r.object;break;}
 s.r.view_live=0;s.r.object=s.r.vptr=0;s.close_submitted=0;s.gone_n=0;
}
/* ---- real settings through the stock model interface (viewUnified2.so). CmnViewProcessDataMgr: vtable slot 3 get(procId,&val) and slot 17 set(procId,val)
 * are exactly what CmnSettingNodeUtil::getValue and ::setValueToModel call. procId (root node property 14) and per-option values (child property 16, else 15;
 * property 17 is the end of a value range) come from the decoded nodes (tools/menu/export_proc.py -> v7_proc_id / v7_optval / v7_opthi).
 * The singleton is a function-local static behind a hidden accessor. ---- */
/* ---- listening on the stock model: patch the element vtable (setValue / setValueExtra / execProc / execProcWithCondition) so every call the official
 * menus make is logged with its process id ("elset" stock, "mset" ours). Installed once, at the first page open. ---- */
static uint32_t pmu_seen[8];
static int(*el_orig_set)(void*,int);static int(*el_orig_extra)(void*,int);static int(*el_orig_exec)(void*);static int(*el_orig_execc)(void*,int);
static uint32_t el_pid(void*el){int pid=-1;uint32_t*vt=*(uint32_t**)el;if(vt)((int(*)(void*,int*))(uintptr_t)vt[4])(el,&pid);return(uint32_t)pid;}
static void pm_snap(const char*tag);
static int el_set(void*el,int v){uint32_t pid=el_pid(el);int r=el_orig_set?el_orig_set(el,v):0;mp_trace_q(s.pm_mine?"mset":"elset",pid,(uint32_t)v,(uint32_t)r);if(pid==18&&!s.pm_mine)pm_snap("snapS");return r;}
static int el_extra(void*el,int v){uint32_t pid=el_pid(el);int r=el_orig_extra?el_orig_extra(el,v):0;mp_trace_q("elext",pid,(uint32_t)v,(uint32_t)r);return r;}
static int el_exec(void*el){uint32_t pid=el_pid(el);int r=el_orig_exec?el_orig_exec(el):0;mp_trace_q("elexec",pid,(uint32_t)r,0);return r;}
static int el_execc(void*el,int v){uint32_t pid=el_pid(el);int r=el_orig_execc?el_orig_execc(el,v):0;mp_trace_q("elexc",pid,(uint32_t)v,(uint32_t)r);return r;}
static int pm_get(int proc,int*out);
static void*pm_find(int proc){   /* the element the manager keeps for a process id (hidden lookup at viewUnified2 link address 0x2e5360, thumb) */
 if(!s.pm_base||!s.pm_obj)return 0;
 return((void*(*)(void*,int))(uintptr_t)(s.pm_base+0x2e5361u))((void*)(uintptr_t)s.pm_obj,proc);
}
static void pm_snap(const char*tag){   /* the settings around focus area, for before / after comparisons */
 static const int procs[]={17,18,252,44,45,46,23,22,81,82};
 for(unsigned i=0;i<sizeof procs/sizeof procs[0];i++){int v;int ok=pm_get(procs[i],&v);mp_trace_q(tag,(uint32_t)procs[i],ok?(uint32_t)v:0xdeadbeefu,0);}
}
static int(*mg_orig17)(void*,int,int);
static int mg_set(void*m,int proc,int val){int r=mg_orig17?mg_orig17(m,proc,val):0;mp_trace_q(s.pm_mine?"mgmine":"mgset",(uint32_t)proc,(uint32_t)val,(uint32_t)r);return r;}
static void el_hooks(void){
 if(s.el_hooked)return;s.el_hooked=1;
 static const int pl[]={9,17,18,25,38,55};
 uint32_t*vt=0;
 for(unsigned i=0;i<sizeof pl/sizeof pl[0];i++){void*el=pm_find(pl[i]);uint32_t vp=el?*(uint32_t*)el:0;mp_trace_f("elv",(uint32_t)pl[i],(uint32_t)(uintptr_t)el,vp);if(pl[i]==18&&vp>0x1000u)vt=(uint32_t*)(uintptr_t)vp;}
 /* manager level: slot 17 is the set the stock menu calls (CmnSettingNodeUtil::setValueToModel) */
 {uint32_t*mv=(uint32_t*)(uintptr_t)*(uint32_t*)(uintptr_t)s.pm_obj;uintptr_t a=(uintptr_t)&mv[17]&~0xfffu;
  if(tsc(125,(long)a,0x2000,3)==0){mg_orig17=(int(*)(void*,int,int))(uintptr_t)mv[17];mv[17]=(uint32_t)(uintptr_t)mg_set;mp_trace_f("mgh",2,(uint32_t)(uintptr_t)mv,(uint32_t)(uintptr_t)mg_orig17);}else mp_trace_f("mgh",1,0,0);}
 if(!vt){mp_trace_f("elh",0,0,0);return;}
 uintptr_t a=(uintptr_t)&vt[22]&~0xfffu,b=((uintptr_t)&vt[27]+4u+0xfffu)&~0xfffu;
 if(tsc(125,(long)a,(long)(b-a),3)!=0){mp_trace_f("elh",1,0,0);return;}   /* mprotect RW: the vtable sits in a read-only relocated segment */
 el_orig_set=(int(*)(void*,int))(uintptr_t)vt[22];el_orig_extra=(int(*)(void*,int))(uintptr_t)vt[25];el_orig_exec=(int(*)(void*))(uintptr_t)vt[26];el_orig_execc=(int(*)(void*,int))(uintptr_t)vt[27];
 vt[22]=(uint32_t)(uintptr_t)el_set;vt[25]=(uint32_t)(uintptr_t)el_extra;vt[26]=(uint32_t)(uintptr_t)el_exec;vt[27]=(uint32_t)(uintptr_t)el_execc;
 mp_trace_f("elh",2,(uint32_t)(uintptr_t)vt,0);
}
static int vu2_cb(void*i,unsigned sz,void*d){(void)sz;const struct{uint32_t addr;const char*name;}*p=i;
 if(p->name){static const char t[]="viewUnified2.so";const char*a=p->name;for(;*a;a++){unsigned k=0;while(t[k]&&a[k]==t[k])k++;if(!t[k]){*(uint32_t*)d=p->addr;return 1;}}}return 0;}
static uint32_t*pm_vt(void){
 extern int dl_iterate_phdr(int(*)(void*,unsigned,void*),void*);
 if(s.pm_state==2)return(uint32_t*)(uintptr_t)*(uint32_t*)(uintptr_t)s.pm_obj;
 if(s.pm_state)return 0;
 s.pm_state=1;uint32_t base=0;dl_iterate_phdr(vu2_cb,&base);
 if(!base){mp_trace_f("pm0",1,0,0);return 0;}
 static const uint8_t sig[8]={0xf8,0xb5,0x00,0xaf,0x10,0x4c,0x11,0x4b};   /* push {r3-r7,lr}; add r7,sp,#0; ldr r4,[pc]; ldr r3,[pc]: the accessor at link address 0x15cb70 */
 const uint8_t*f=(const uint8_t*)(uintptr_t)(base+0x15cb70u);
 for(unsigned i=0;i<8;i++)if(f[i]!=sig[i]){mp_trace_f("pm0",2,base,0);return 0;}
 void*(*acc)(void)=(void*(*)(void))(uintptr_t)(base+0x15cb71u);
 void*m=acc();if(!m||*(volatile uint32_t*)m<0x1000u){mp_trace_f("pm0",3,base,(uint32_t)(uintptr_t)m);return 0;}
 s.pm_obj=(uint32_t)(uintptr_t)m;s.pm_base=base;s.pm_state=2;mp_trace_f("pm1",base,s.pm_obj,*(uint32_t*)m);el_hooks();
 return(uint32_t*)(uintptr_t)*(uint32_t*)m;
}
static int pm_ready(void){return pm_vt()!=0;}
static int pm_get(int proc,int*out){uint32_t*vt=pm_vt();if(!vt)return 0;*out=0x7fffffff;((int(*)(void*,int,int*))(uintptr_t)vt[3])((void*)(uintptr_t)s.pm_obj,proc,out);return *out!=0x7fffffff;}
static void pm_set(int proc,int val){uint32_t*vt=pm_vt();if(vt){s.pm_mine=1;((int(*)(void*,int,int))(uintptr_t)vt[17])((void*)(uintptr_t)s.pm_obj,proc,val);s.pm_mine=0;}}
#if defined(A7_DOF_PROBE) || defined(A7_DOF_BRACKET)
static char dof_root[48];
/* shallow dirent count; when sub is non-null also list subdirectory names (for DCIM/<folder>) */
static int dof_dir(const char*path,char sub[][32],int maxsub){
 long fd=tsc(5,(long)(uintptr_t)path,0,0);
 if(fd<0)return -1;
 uint8_t b[1024];int n=0,ns=0;
 for(;;){
  long got=tsc(217,fd,(long)(uintptr_t)b,sizeof b);
  if(got<=0)break;
  for(long o=0;o<got;){
   unsigned reclen=*(uint16_t*)(b+o+16);
   const char*name=(const char*)(b+o+19);
   unsigned type=b[o+18];
   if(name[0]!='.'||(name[1]&&!(name[1]=='.'&&!name[2]))){
    n++;
    if(sub&&type==4&&ns<maxsub){unsigned k=0;while(name[k]&&k<31){sub[ns][k]=name[k];k++;}sub[ns][k]=0;ns++;}
   }
   if(!reclen)break;
   o+=reclen;
  }
 }
 tsc(6,fd,0,0);
 if(sub)sub[ns][0]=0;
 return n;
}
static int dof_dcim_count(void){
 if(!dof_root[0])return -1;
 char p[96];unsigned a=0,b=0;
 while(dof_root[a]){p[a]=dof_root[a];a++;}
 p[a++]='/';p[a++]='D';p[a++]='C';p[a++]='I';p[a++]='M';p[a]=0;
 char subs[8][32];
 if(dof_dir(p,subs,8)<0)return -1;
 int total=0;
 for(unsigned i=0;i<8&&subs[i][0];i++){
  char q[128];unsigned k=0;while(p[k]){q[k]=p[k];k++;}q[k++]='/';
  unsigned j=0;while(subs[i][j]){q[k++]=subs[i][j];j++;}q[k]=0;
  int c=dof_dir(q,0,0);if(c>0)total+=c;
 }
 return total;
}
static int dof_has(const char*a,const char*sub){for(unsigned i=0;a[i];i++){unsigned k=0;while(sub[k]&&a[i+k]==sub[k])k++;if(!sub[k])return 1;}return 0;}
static int dof_eq(const char*a,const char*b){while(*a&&*a==*b){a++;b++;}return !*a&&!*b;}
static void dof_find_root(void){
 long fd=tsc(5,(long)(uintptr_t)"/proc/mounts",0,0);
 if(fd<0)return;
 static char b[4096];long n=tsc(3,fd,(long)(uintptr_t)b,sizeof b-1);tsc(6,fd,0,0);
 if(n<=0)return;b[n]=0;
 long out=tsc(5,(long)(uintptr_t)"/tmp/a7r_mounts.txt",0x241,0644);
 if(out>=0){tsc(4,out,(long)(uintptr_t)b,n);tsc(6,out,0,0);}
 for(char*p=b;*p;){
  char*nl=p;while(*nl&&*nl!='\n')nl++;
  char save=*nl;*nl=0;
  char*t1=p;while(*t1&&*t1!=' ')t1++;
  if(*t1){*t1=0;char*t2=t1+1;while(*t2&&*t2!=' ')t2++;
   if(*t2){*t2=0;char*t3=t2+1;while(*t3&&*t3!=' ')t3++;
    if(*t3){*t3=0;
     if((dof_eq(t3,"vfat")||dof_eq(t3,"exfat")||dof_eq(t3,"msdos"))&&(dof_has(p,"mmc")||dof_has(p,"sd"))&&!dof_root[0]){
      unsigned k=0;while(t2[k]&&k<47){dof_root[k]=t2[k];k++;}dof_root[k]=0;
     }
    }
   }
  }
  *nl=save;p=*nl?nl+1:nl;
 }
}
#endif
#ifdef A7_DOF_SWH
/* Closed-loop direct-drive DOF bracketing:
 *   - Uses setFocusWaterHousing(DS_ARG1, dir) x DS_REPS (default: arg1=3 x 2 = 2x far-large).
 *   - Polls getFocusDistance() every 100ms for settle detection (stops early, fallback timeout).
 *   - Uses getFocusDistance() to close the return-to-center loop within +/- DS_DEADBAND.
 *   - Reuses camera-verified physical shutter trigger (0x1f4/0xa7) and BLE S1/S2 capture queue. */
extern void*dlsym(void*,const char*);
extern int dl_iterate_phdr(int(*)(void*,unsigned,void*),void*);
#ifndef DS_KEY_S1
#define DS_KEY_S1 0x1c000004u
#endif
#ifndef DS_KEY_S2
#define DS_KEY_S2 0x1c000005u
#endif
#ifndef DS_ARG1
#define DS_ARG1 3               /* camera-verified large step tier */
#endif
#ifndef DS_REPS
#define DS_REPS 2u              /* 2x large tier per bracket step */
#endif
#ifndef DS_NEAR_ARG2
#define DS_NEAR_ARG2 0          /* camera-verified: arg2=0 moves nearer */
#endif
#ifndef DS_FAR_ARG2
#define DS_FAR_ARG2 1           /* camera-verified: arg2=1 moves farther */
#endif
#ifndef DS_MF_VAL
#define DS_MF_VAL 6
#endif
#ifndef DS_WAIT2_TICKS
#define DS_WAIT2_TICKS 2u       /* post-settle margin before S1 (0.2s) */
#endif
#ifndef DS_S1_TICKS
#define DS_S1_TICKS 2u          /* S1 -> S2 lead time (0.2s) */
#endif
#ifndef DS_S2_TICKS
#define DS_S2_TICKS 3u  /* retain the verified shutter queue window */
#endif
#ifndef DS_POLL_MAX
#define DS_POLL_MAX 12u         /* max wait per SWH call (1.2s) */
#endif
#ifndef DS_OPENLOOP_TICKS
#define DS_OPENLOOP_TICKS 8u    /* fallback wait if getFocusDistance < 0 */
#endif
#ifndef DS_DEADBAND
#define DS_DEADBAND 1           /* return-to-center tolerance */
#endif
#ifndef DS_WALL_TICKS
#define DS_WALL_TICKS 6u        /* 调用后约 0.5s 距离仍未变化 => 判定到达对焦极限（撞墙） */
#endif
#include "capture_gate.h"
static struct capture_gate gate;
static unsigned ds_phase,ds_rem,ds_total,ds_t,ds_saved,ds_leg,ds_k,ds_kk;
static unsigned ds_rep,ds_shoot,ds_ret_n,ds_ret_max,ds_moved,ds_same,ds_stuck,ds_wmiss,ds_near_wall;
static unsigned ds_step_opt=1u,ds_far_only;   /* 步幅档位 0=精细(2)/1=标准(4)/2=大幅(6)；ds_far_only=1 仅向远端 */
static int ds_dir,ds_center,ds_d0,ds_dprev,ds_mf0,ds_ma0;
static unsigned ds_cur_arg1(void){   /* A7R3 固件 setFocusWaterHousing 合法档位 1..5（6 越界拒收）；用 if/else 避开 zig cc 三元链误编译 */
  if(ds_step_opt==0u)return 2u;
  if(ds_step_opt==2u)return 5u;
  return (unsigned)DS_ARG1;
}
static uint32_t ds_step_item(void){
  static uint32_t it=0xffffffffu;
  if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="景深步幅";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
  return it;
}
static int(*ds_capture_status)(void);
static unsigned ds_seen_idle,ds_capture_seen;
#ifdef A7_TIMED_BULB
static int tb_hook_install(void);
static void tb_hook_remove(void);
/* Pass through both S2 edges unchanged. 1 waiting, 2 down, 3 up. */
static unsigned ds_edge;
static void ds_unwatch(void){
  if(__atomic_exchange_n(&ds_edge,0u,__ATOMIC_ACQ_REL))tb_hook_remove();
}
#else
static void ds_unwatch(void){}
#endif
static int(*ds_alloc)(uint32_t,void**,uint32_t,uint32_t);
static int(*ds_send)(uint32_t,void*);
static int(*ds_swh)(signed char,int);
static int(*ds_dist)(void);
static int ds_has(const char*a,const char*b){for(;*a;a++){const char*x=a,*y=b;while(*x&&*y&&*x==*y){x++;y++;}if(!*y)return 1;}return 0;}
static int ds_cb(void*i,unsigned sz,void*d){
  (void)sz;
  const struct{uint32_t addr;const char*name;}*p=i;
  if(p&&p->name&&ds_has(p->name,"viewUnified2.so")){*(uint32_t*)d=p->addr;return 1;}
  return 0;
}
static void ds_resolve(void){
  if(!ds_capture_status){
    ds_capture_status=(int(*)(void))(uintptr_t)dlsym(0,"_ZN28CmnViewModelWrpStlRecCapture13captureStatusEv");
    if(!ds_capture_status){
      uint32_t vu2=0;dl_iterate_phdr(ds_cb,&vu2);
      if(vu2)ds_capture_status=(int(*)(void))(uintptr_t)(vu2+0x3ce6e1u);
    }
  }
  if(!ds_alloc){
    ds_alloc=(int(*)(uint32_t,void**,uint32_t,uint32_t))(uintptr_t)dlsym(0,"osal_valloc_msg_wait");
    ds_send=(int(*)(uint32_t,void*))(uintptr_t)dlsym(0,"osal_snd_msg");
  }
  if(!ds_swh||!ds_dist){
    ds_swh=(int(*)(signed char,int))(uintptr_t)dlsym(0,"_ZN34CmnViewModelWrpCameraWPHFocusDrive20setFocusWaterHousingEai");
    ds_dist=(int(*)(void))(uintptr_t)dlsym(0,"_ZN26CmnViewModelWrpCameraFocus16getFocusDistanceEv");
    if(!ds_swh||!ds_dist){
      uint32_t vu2=0;dl_iterate_phdr(ds_cb,&vu2);
      if(!ds_swh&&vu2)ds_swh=(int(*)(signed char,int))(uintptr_t)(vu2+0x2e8dedu);
      if(!ds_dist&&vu2)ds_dist=(int(*)(void))(uintptr_t)(vu2+0x3d1c25u);
    }
  }
  mp_trace_f("dssym",(uint32_t)(uintptr_t)ds_swh,(uint32_t)(uintptr_t)ds_dist,(uint32_t)(uintptr_t)ds_send);
}
static int ds_key(uint32_t key,uint32_t state){
  if(!ds_alloc||!ds_send)return -1;
  uint32_t*m=0;int rc=ds_alloc(0x007a0020u,(void**)&m,16,1);
  if(rc||!m)return rc?rc:-2;
  for(unsigned i=0;i<4;i++)m[i]=0;
  m[-1]=0u;m[0]=key;m[2]=state;
  rc=ds_send(0x007a0020u,m);
  mp_trace_f("dsk",key,state,(uint32_t)rc);
  return rc;
}
static void ds_finish(unsigned why){
  ds_unwatch();
  ds_key(DS_KEY_S2,0);ds_key(DS_KEY_S1,0);
  if(ds_saved){pm_set(17,ds_mf0);pm_set(240,ds_ma0);ds_saved=0;}
#ifdef A7_DOF_CAMNAME
  /* Cancel before the physical trigger (phases 1/7): the reserved center frame
   * was never shot, so drop it instead of leaving abort blocked forever. */
  if((ds_phase==1u||ds_phase==7u)&&dof_menu_txn())dof_menu_drop_unshot(dof_menu_txn());
#endif
  int rc=cg_end(&gate,why!=0);if(rc)mp_trace_f("dnerr",rc,why,0);
  mp_trace_f("dsend",why,ds_rem,ds_total);
  ds_phase=0;
}
static uint32_t ds_item(void){
  static uint32_t it=0xffffffffu;
  if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="景深合成";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
  return it;
}
static int ds_shutter_cur(uint32_t*out_num){
 uint32_t vu2=0;dl_iterate_phdr(ds_cb,&vu2);
 if(!vu2)return -1;
 volatile uint32_t*slot=(volatile uint32_t*)(uintptr_t)(vu2+0x008cb978u);
 uint32_t fp=*slot;if(fp<0x1000u)return -1;
 int(*fn)(int,void*)=(int(*)(int,void*))(uintptr_t)fp;
 uint8_t buf[32];for(unsigned i=0;i<sizeof buf;i++)buf[i]=0;
 (void)fn(1,buf);
 if(buf[12]!=1u)return -1;
 *out_num=(uint32_t)buf[0]|((uint32_t)buf[1]<<8);
 return 0;
}
static void ds_request(unsigned opt){
  if(!opt){if(ds_phase)ds_finish(3);return;}
  if(ds_phase||opt>7u)return;
  {uint32_t sn=0;if(ds_shutter_cur(&sn)==0&&sn==0xffffu){mp_trace_f("dbbulb",sn,0xff00u,opt);return;}}
  int rc=cg_begin(&gate);if(rc){mp_trace_f("dnerr",rc,0,0);return;}
  static const unsigned ktab[8]={0u,2u,3u,5u,10u,3u,5u,10u};
  unsigned k=ktab[opt];ds_kk=k;
  ds_far_only=(opt>=5u)?1u:0u;
  ds_total=ds_rem=ds_far_only?(k+1u):(2u*k+1u);
  ds_phase=1;ds_t=0;ds_seen_idle=ds_capture_seen=0;ds_leg=0;ds_k=0;ds_saved=0;ds_center=-1;ds_near_wall=0;
  mp_trace_f("dsgo",ds_total,ds_kk,(ds_cur_arg1()<<8)|(ds_far_only<<4)|DS_REPS);
  s1_exit();
}
static void ds_issue_step(void){
  ds_d0=ds_dist?ds_dist():-1;
  ds_dprev=ds_d0;ds_moved=0;ds_same=0;
  unsigned arg1=ds_cur_arg1();
  int rc=ds_swh((signed char)arg1,ds_dir);
  mp_trace_f("dsd0",(uint32_t)ds_leg,(uint32_t)ds_d0,arg1);
  mp_trace_f("dscall",(uint32_t)ds_leg,(uint32_t)ds_dir,(uint32_t)rc);
}
static void ds_start_move(int dir,unsigned reps,unsigned shoot){
  ds_dir=dir;ds_rep=reps;ds_shoot=shoot;ds_t=0;ds_d0=-1;ds_dprev=-1;ds_moved=0;ds_same=0;ds_wmiss=0;ds_phase=10;
  ds_issue_step();   /* 立即下发 SWH，避免每步白等 1 个 tick */
}
static void ds_tick(void){
  if(!ds_phase)return;
  ds_t++;
  if(ds_phase>=2u&&s.r.view_live){ds_finish(1);s1_exit();return;}
  switch(ds_phase){
   case 1:
    if(s.r.view_live){if(ds_t>50u)ds_finish(2);break;}
    if(ds_t<5u)break;
    ds_resolve();
    if(!ds_swh||!ds_alloc||!ds_send){ds_finish(4);break;}
    {int a=pm_get(17,&ds_mf0),b=pm_get(240,&ds_ma0);
     if(!a||!b){ds_finish(4);break;}
     ds_saved=1;pm_set(17,DS_MF_VAL);pm_set(240,0);}
    ds_phase=7;ds_t=0;break;
   case 7:
    /* First observe idle, then wait for a full S2 cycle and idle again. */
    if(!ds_capture_status){ds_finish(4);break;}
    {
      int cs=ds_capture_status();
      if(!ds_seen_idle&&cs==0){
#ifdef A7_TIMED_BULB
        if(tb_hook_install()){ds_finish(4);break;}
        __atomic_store_n(&ds_edge,1u,__ATOMIC_RELEASE);
#endif
        mp_trace_f("dsidle",ds_t,0,0);
        ds_seen_idle=1;
      }
      if(ds_seen_idle&&(cs==2||cs==3))ds_capture_seen=1;
#ifdef A7_TIMED_BULB
      if(!cs&&__atomic_load_n(&ds_edge,__ATOMIC_ACQUIRE)==3u){
#else
      if(!cs&&ds_capture_seen){
#endif
        ds_unwatch();
        mp_trace_f("dscap",ds_capture_seen,ds_t,0);
        ds_rem--;ds_leg=ds_far_only?2u:0u;ds_k=ds_kk;
        ds_center=ds_dist?ds_dist():-1;
        mp_trace_f("dsctr",(uint32_t)ds_center,ds_kk,ds_far_only);
        mp_trace_f("dssh",ds_total-ds_rem,ds_rem,1);
        ds_phase=5;ds_t=0;break;
      }
    }
    if(ds_t>=6000u)ds_finish(10);
    break;
   case 5:
    if(ds_leg==0u){
      if(ds_k)ds_start_move(DS_NEAR_ARG2,DS_REPS,1u);
      else{ds_leg=1;ds_ret_max=ds_kk*DS_REPS+2u;ds_ret_n=0;ds_stuck=0;ds_phase=11;ds_t=0;}
    }else if(ds_leg==2u){
      if(ds_k)ds_start_move(DS_FAR_ARG2,DS_REPS,1u);
      else{ds_leg=3;ds_ret_max=ds_kk*DS_REPS+2u;ds_ret_n=0;ds_stuck=0;ds_phase=11;ds_t=0;}
    }else{if(cg_pending(&gate)){if(ds_t>=300u)ds_finish(12);break;}ds_finish(0);}
    break;
   case 10: {
    int d=ds_dist?ds_dist():-1;
    int done=0;
    if(ds_d0>=0&&d>=0){
      if(d!=ds_d0)ds_moved=1;
      if(ds_moved){
        if(d==ds_dprev)ds_same++;else ds_same=0;
        if(ds_same>=1u)done=1;
      }
      ds_dprev=d;
      if(ds_t>=DS_POLL_MAX)done=1;
      if(!ds_moved&&ds_t>=DS_WALL_TICKS)done=1;   /* 撞墙早停：不再傻等满 DS_POLL_MAX */
    }else{
      if(ds_t>=DS_OPENLOOP_TICKS)done=1;
    }
    if(done){
      mp_trace_f("dspos",(uint32_t)ds_leg,(uint32_t)d,ds_t);
      if(!ds_shoot&&ds_d0>=0&&d>=0){if(!ds_moved)ds_stuck++;else ds_stuck=0;}
      if(ds_shoot&&ds_d0>=0&&d>=0){
        if(!ds_moved){
          unsigned lim=(ds_leg==2u&&ds_near_wall)?5u:1u;
          ds_wmiss++;
          if(ds_wmiss<lim){
            /* 近端撞墙后从限位起步往远：最多重试 5 次以爬出 250 死区 */
            mp_trace_f("dswrty",(uint32_t)ds_leg,(uint32_t)d,ds_wmiss);
            ds_t=0;ds_issue_step();break;
          }
          /* 达到上限：确认真撞墙，本张不拍，跳过本侧剩余张数，直接进入回中心 */
          if(ds_leg==0u)ds_near_wall=1u;
          mp_trace_f("dswall",(uint32_t)ds_leg,(uint32_t)d,ds_k);
          ds_wmiss=0;ds_rem-=ds_k;ds_k=0;ds_phase=5;ds_t=0;break;
        }
        ds_wmiss=0;
        if(ds_leg==2u)ds_near_wall=0;
      }
      if(ds_rep>1u){ds_rep--;ds_t=0;ds_issue_step();break;}
      if(ds_shoot){ds_phase=2;ds_t=0;}
      else{ds_phase=11;ds_t=0;}
    }
    break;
   }
   case 11: {
    int d=ds_dist?ds_dist():-1;
    int at_center=0;
    if(ds_center>=0&&d>=0){
      if(ds_leg==1u&&d>=ds_center-DS_DEADBAND)at_center=1;
      if(ds_leg==3u&&d<=ds_center+DS_DEADBAND)at_center=1;
      if(ds_stuck>=2u)at_center=1;
      if(ds_ret_n>=ds_ret_max)at_center=1;
    }else{
      if(ds_ret_n>=ds_kk*DS_REPS)at_center=1;
    }
    if(at_center){
      if(ds_leg!=1u&&cg_pending(&gate)){if(ds_t>=300u)ds_finish(12);break;}   /* 结束事务前确认尾帧改名完毕，防 DN_BUSY */
      mp_trace_f("dsret",ds_leg,(uint32_t)d,ds_ret_n);
      if(ds_leg==1u){ds_leg=2;ds_k=ds_kk;ds_phase=5;ds_t=0;}
      else{ds_finish(0);}
    }else{
      ds_ret_n++;
      ds_start_move(ds_leg==1u?DS_FAR_ARG2:DS_NEAR_ARG2,1u,0u);
    }
    break;
   }
   case 2: if(ds_t>=DS_WAIT2_TICKS){if(cg_pending(&gate)){if(ds_t>=300u)ds_finish(12);break;}if(cg_next(&gate)){ds_finish(11);break;}if(ds_key(DS_KEY_S1,1)){ds_finish(5);break;}ds_phase=3;ds_t=0;}break;
   case 3: if(ds_t>=DS_S1_TICKS){if(ds_key(DS_KEY_S2,1)){ds_finish(6);break;}ds_phase=4;ds_t=0;}break;
   case 4: if(ds_t>=DS_S2_TICKS){ds_key(DS_KEY_S2,0);ds_key(DS_KEY_S1,0);ds_rem--;ds_k--;mp_trace_f("dssh",ds_total-ds_rem,ds_rem,ds_leg);ds_phase=5;ds_t=0;}break;
   default: ds_finish(8);break;
  }
}
#endif
#ifdef A7_TIMED_BULB
/* ---- 定时B门 v2（纯用户态，2026-12-23）：
 *   - 按键：hook libObj.so GOT osal_rcv_msg_tmo(0x121c8c0) 截获 QID 0x007a0020 真实按键事件
 *     （w[0]=key, w[2]=status 1按下/0松开；全按 S2=0x00a7，半按 S1=0x01f1）。全按按下时把消息原样
 *     放行让相机自己开始 B 门曝光；曝光中再收到全按按下则吞掉做取消。
 *   - 保持曝光：布防时用 /dev/mem 把 RTOS av-cam 的 S2_OFF 处理打补丁（PA 0x038d1b94: 0xb9bc→0xe017，
 *     跳过物理松手的结束处理），结束时恢复原字节。与 bulb14 同一 /dev/mem 方式。
 *   - 结束/取消：恢复补丁 → 向 RTOS 队列 0x00040193 发 12 字节 s2_off 包 → S2=0/S1=0 →
 *     captureStatus()==0 确认（3 s 超时；重试期间必要时 stopCapture 兜底）。
 *   - 默认关；与景深包围共用 gate 互斥；一次选择只拍一张，结束后菜单归「关」不再自动重布防。 */
static long tsc6(long n,long a,long b,long c,long d,long e,long f);
#define TB_KEY_S2 0x00a7u
#define TB_KEY_S1 0x01f1u
#define TB_KEY_PASS_TAG 0x5a3e0001u
#define TB_DM_SHUTTER_SPEED 1
#define TB_SHUTTER_BULB 0xffffu
#define TB_VU2_DS_READ_GOT 0x008cb978u
#define TB_ARM_TIMEOUT_MS 120000u
#define TB_QID_INPUT 0x007a0020u
#define TB_QID_RTOS_REL 0x00040193u
#define TB_GOT_RCV 0x0121c8c0u
#define TB_GOT_FREE 0x0121c7a8u
#define TB_S2_OFF_PA 0x038d1b94u
#define TB_S2_OFF_ORIG 0xb9bcu
#define TB_S2_OFF_PATCH 0xe017u
#define TB_S2_ON_PA 0x038d1c36u
#define TB_S2_ON_ORIG 0xb328u

static uint32_t tb_item(void){
 static uint32_t it=0xffffffffu;
 if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="定时B门";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
 return it;
}
static uint32_t tb_sec_item(void){
 static uint32_t it=0xffffffffu;
 if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="自定义秒数";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
 return it;
}
static uint32_t tb_cont_item(void){
 static uint32_t it=0xffffffffu;
 if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="B门模式";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
 return it;
}
static uint32_t tb_now_ms(void){
 struct{int32_t sec,nsec;}ts={0,0};
 if(tsc(263,1,(long)(uintptr_t)&ts,0))return 0u;
 return (uint32_t)ts.sec*1000u+(uint32_t)ts.nsec/1000000u;
}
/* tb_cont_mode: 0=单张, 1=连续(手动再按), 2=星轨间隔(自动循环), 3=HDR 3张(T/4 -> T -> 4T) */
static unsigned tb_opt_saved,tb_sec_saved,tb_last_opt,tb_cont_mode,tb_rearm_opt,tb_rearm_pend;
static unsigned tb_seq_mode,tb_seq_step,tb_seq_base_sec,tb_seq_wait,tb_auto_fire,tb_fire_wait,tb_fire_retry,tb_ble_shot;
static unsigned tb_mf_saved,tb_mf_rest_wait;
static int tb_mf0;
static void tb_mf_lock(void){
 if(tb_mf_saved)return;
 int v=0;if(pm_ready()&&pm_get(17,&v)){tb_mf0=v;tb_mf_saved=1u;tb_mf_rest_wait=0u;if(v!=DS_MF_VAL)pm_set(17,DS_MF_VAL);mp_trace_f("tbmfl",(uint32_t)v,DS_MF_VAL,0);}
}
static void tb_mf_restore(int now_flag){
 if(!tb_mf_saved)return;
 if(!now_flag){tb_mf_rest_wait=3u;return;}
 tb_mf_saved=0u;tb_mf_rest_wait=0u;
 if(tb_mf0!=DS_MF_VAL&&pm_ready())pm_set(17,tb_mf0);
 mp_trace_f("tbmfr",(uint32_t)tb_mf0,0,0);
}
static unsigned tb_custom(void){
 return tb_custom_seconds(tb_sec_saved);
}
static unsigned tb_hdr_sec(unsigned base,unsigned step){
 unsigned s=base;
 if(step==0u)s=(base+2u)/4u;
 else if(step==2u)s=base*4u;
 if(s<1u)s=1u;
 if(s>600u)s=600u;
 return s;
}
/* ---- 偏好持久化 (/setting/a7r_ext_prefs)：保存景深步幅、自定义秒数、B门模式与上次B门档位（绝不持久化布防态） ---- */
#define EXT_PREFS_FILE "/setting/a7r_ext_prefs"
static uint8_t ext_prefs_loaded;
static void ext_prefs_save(void){
 uint8_t b[10];
 b[0]='A';b[1]='7';b[2]='P';b[3]='1';
 b[4]=(uint8_t)(ds_step_opt<=2u?ds_step_opt:1u);
 b[5]=(uint8_t)(tb_sec_saved<TB_CUSTOM_COUNT?tb_sec_saved:0u);
 b[6]=(uint8_t)(tb_cont_mode<=3u?tb_cont_mode:0u);
 b[7]=(uint8_t)(tb_last_opt<TB_OPT_COUNT?tb_last_opt:0u);
 uint8_t ck=0x5au;for(unsigned i=0;i<8u;i++)ck^=b[i];
 b[8]=ck;b[9]=(uint8_t)(~ck);
 long fd=tsc(5,(long)(uintptr_t)EXT_PREFS_FILE,0x241,0644);
 if(fd<0)return;
 (void)tsc(4,fd,(long)(uintptr_t)b,sizeof b);(void)tsc(118,fd,0,0);(void)tsc(6,fd,0,0);
}
static void ext_prefs_load(void){
 if(ext_prefs_loaded)return;
 ext_prefs_loaded=1u;
 uint8_t b[10];
 long fd=tsc(5,(long)(uintptr_t)EXT_PREFS_FILE,0,0);
 if(fd<0)return;
 long n=tsc(3,fd,(long)(uintptr_t)b,sizeof b);(void)tsc(6,fd,0,0);
 if(n!=(long)sizeof b||b[0]!='A'||b[1]!='7'||b[2]!='P'||b[3]!='1')return;
 uint8_t ck=0x5au;for(unsigned i=0;i<8u;i++)ck^=b[i];
 if(b[8]!=ck||b[9]!=(uint8_t)(~ck))return;
 if(b[4]<=2u)ds_step_opt=b[4];
 if(b[5]<TB_CUSTOM_COUNT)tb_sec_saved=b[5];
 if(b[6]<=3u)tb_cont_mode=b[6];
 if(b[7]<TB_OPT_COUNT)tb_last_opt=b[7];
 mp_trace_f("prfld",((uint32_t)ds_step_opt<<16)|((uint32_t)tb_sec_saved<<8)|tb_cont_mode,tb_last_opt,0);
}
static int(*tb_capst)(void);
static int(*tb_expmode)(void);
static int(*tb_stop_cap)(int);
typedef int(*tb_ds_fn)(int,void*);
static tb_ds_fn tb_orig_ds;
static volatile uint32_t *tb_ds_slot;
static uint32_t tb_ds_orig;
static volatile uint32_t tb_ds_num,tb_ds_den,tb_ds_valid,tb_ds_ok;
static volatile unsigned tb_arm_ok;
static int tb_ds_hook(int id,void*out){
 int rc=tb_orig_ds?tb_orig_ds(id,out):-1;
 if(id==TB_DM_SHUTTER_SPEED&&out){
  uint16_t*u=(uint16_t*)out;
  __atomic_store_n(&tb_ds_num,u[0],__ATOMIC_RELAXED);
  __atomic_store_n(&tb_ds_den,u[1],__ATOMIC_RELAXED);
  __atomic_store_n(&tb_ds_valid,u[6]==1u?1u:0u,__ATOMIC_RELAXED);
 }
 return rc;
}
static int tb_ds_install(void){
 if(__atomic_load_n(&tb_ds_ok,__ATOMIC_ACQUIRE))return 0;
 extern int dl_iterate_phdr(int(*)(void*,unsigned,void*),void*);
 uint32_t vu2=0;dl_iterate_phdr(vu2_cb,&vu2);
 if(!vu2)return -1;
 volatile uint32_t*slot=(volatile uint32_t*)(uintptr_t)(vu2+TB_VU2_DS_READ_GOT);
 uint32_t orig=*slot;
 if(orig<0x1000u)return -2;
 tb_ds_fn fn=(tb_ds_fn)(uintptr_t)orig;
 uint8_t dummy[32];
 for(unsigned i=0;i<sizeof dummy;i++)dummy[i]=0;
 (void)fn(TB_DM_SHUTTER_SPEED,dummy);
 uint16_t*du=(uint16_t*)dummy;
 if(dummy[12]==1u){
  __atomic_store_n(&tb_ds_num,du[0],__ATOMIC_RELAXED);
  __atomic_store_n(&tb_ds_den,du[1],__ATOMIC_RELAXED);
  __atomic_store_n(&tb_ds_valid,1u,__ATOMIC_RELAXED);
 }
 tb_orig_ds=fn;tb_ds_slot=slot;tb_ds_orig=orig;
 __atomic_store_n(&tb_ds_ok,1u,__ATOMIC_RELEASE);
 *slot=(uint32_t)(uintptr_t)&tb_ds_hook;
 mp_trace_f("tbds",orig,du[0],((uint32_t)du[1]<<16)|(dummy[12]==1u?0x10000u:0u));
 return 0;
}
static void tb_ds_remove(void){
 if(!__atomic_load_n(&tb_ds_ok,__ATOMIC_ACQUIRE))return;
 __atomic_store_n(&tb_ds_ok,0u,__ATOMIC_RELEASE);
 if(tb_ds_slot&&*tb_ds_slot==(uint32_t)(uintptr_t)&tb_ds_hook)*tb_ds_slot=tb_ds_orig;
 tb_ds_slot=0;
 __atomic_store_n(&tb_ds_valid,0u,__ATOMIC_RELAXED);
}
static void tb_resolve(void){
 if(!ds_alloc||!ds_send)ds_resolve();
 if(tb_capst&&tb_expmode&&tb_stop_cap)return;
 extern int dl_iterate_phdr(int(*)(void*,unsigned,void*),void*);
 if(!tb_capst)tb_capst=(int(*)(void))(uintptr_t)dlsym(0,"_ZN28CmnViewModelWrpStlRecCapture13captureStatusEv");
 if(!tb_expmode)tb_expmode=(int(*)(void))(uintptr_t)dlsym(0,"_ZN33CmnViewModelWrpCameraExposureMode21getExposureModeActValEv");
 if(!tb_stop_cap)tb_stop_cap=(int(*)(int))(uintptr_t)dlsym(0,"_ZN28CmnViewModelWrpStlRecCapture11stopCaptureEi");
 if(!tb_capst||!tb_expmode||!tb_stop_cap){
  uint32_t vu2=0;dl_iterate_phdr(vu2_cb,&vu2);
  if(vu2){if(!tb_capst)tb_capst=(int(*)(void))(uintptr_t)(vu2+0x3ce6e1u);
   if(!tb_expmode)tb_expmode=(int(*)(void))(uintptr_t)(vu2+0x3a0af1u);
   if(!tb_stop_cap)tb_stop_cap=(int(*)(int))(uintptr_t)(vu2+0x3ce579u);}
 }
 mp_trace_f("tbsym",(uint32_t)(uintptr_t)tb_capst,(uint32_t)(uintptr_t)tb_expmode,(uint32_t)(uintptr_t)tb_stop_cap);
}
static int tb_bulb_ready(void){
 tb_resolve();if(!tb_expmode)return -1;
 if(tb_expmode()!=4)return 0;
 if(gate.state==CG_IDLE){
  if(tb_ds_install()!=0)return -1;
  if(!__atomic_load_n(&tb_ds_valid,__ATOMIC_ACQUIRE))return 0;
  if(__atomic_load_n(&tb_ds_num,__ATOMIC_ACQUIRE)!=TB_SHUTTER_BULB)return 0;
 } else if(gate.state==CG_ARMED){
  if(tb_ds_install()!=0)return -1;
  if(!__atomic_load_n(&tb_arm_ok,__ATOMIC_ACQUIRE)){
   if(!__atomic_load_n(&tb_ds_valid,__ATOMIC_ACQUIRE))return 0;
   if(__atomic_load_n(&tb_ds_num,__ATOMIC_ACQUIRE)!=TB_SHUTTER_BULB)return 0;
  }
 }
 return 1;
}
static int tb_armed_valid(void){
 if(!tb_expmode||tb_expmode()!=4)return 0;
 if(!__atomic_load_n(&tb_ds_valid,__ATOMIC_ACQUIRE))return 0;
 return __atomic_load_n(&tb_ds_num,__ATOMIC_ACQUIRE)==TB_SHUTTER_BULB;
}
static unsigned tb_release_accepted;
static int tb_released(void){
 tb_resolve();if(!tb_capst)return -1;
 int cs=tb_capst();
 if(!cs)return 1;
 return cs==3&&tb_release_accepted?CG_PROCESSING:0;
}
/* ---- /dev/mem S2_OFF 补丁（原值校验+回读+回滚） ---- */
static long g_tb_fd=-1;
static int tb_mrd(uint16_t*out,uint32_t pa){
 if(g_tb_fd<0)g_tb_fd=tsc(5,(long)(uintptr_t)"/dev/mem",0x2,0);
 if(g_tb_fd<0)return -1;
 long r=tsc6(180,g_tb_fd,(long)(uintptr_t)out,2,0,(long)pa,0);
 return r==2?0:-1;
}
static int tb_mwr(uint16_t v,uint32_t pa){
 if(g_tb_fd<0)g_tb_fd=tsc(5,(long)(uintptr_t)"/dev/mem",0x2,0);
 if(g_tb_fd<0)return -1;
 long r=tsc6(181,g_tb_fd,(long)(uintptr_t)&v,2,0,(long)pa,0);
 return r==2?0:-1;
}
static volatile int tb_patched;
static int tb_patch_apply(int on){
 uint16_t off=0,onv=0;
 if(tb_mrd(&off,TB_S2_OFF_PA)||tb_mrd(&onv,TB_S2_ON_PA)){mp_trace_f("tbpt",0u,0u,0xffffu);return -1;}
 if(on){
  if(onv!=TB_S2_ON_ORIG){mp_trace_f("tbpt",1u,off,onv);return -4;}
  if(off==TB_S2_OFF_ORIG){
   if(tb_mwr(TB_S2_OFF_PATCH,TB_S2_OFF_PA))return -2;
   uint16_t rb=0;
   if(tb_mrd(&rb,TB_S2_OFF_PA)||rb!=TB_S2_OFF_PATCH){tb_mwr(TB_S2_OFF_ORIG,TB_S2_OFF_PA);return -3;}
  } else if(off!=TB_S2_OFF_PATCH){mp_trace_f("tbpt",2u,off,onv);return -4;}
  tb_patched=1;return 0;
 }
 if(off==TB_S2_OFF_PATCH){
  if(tb_mwr(TB_S2_OFF_ORIG,TB_S2_OFF_PA))return -5;
  uint16_t rb=0;
  if(tb_mrd(&rb,TB_S2_OFF_PA)||rb!=TB_S2_OFF_ORIG)return -6;
 } else if(off!=TB_S2_OFF_ORIG)return -4;
 tb_patched=0;return 0;
}
/* ---- libObj osal_rcv_msg_tmo GOT hook：捕获真实 S2 按键事件 ---- */
typedef int(*tb_rcv_fn)(unsigned,void**,int);
typedef int(*tb_free_fn)(unsigned,void*);
static tb_rcv_fn tb_orig_rcv;
static tb_free_fn tb_free_msg;
static volatile int tb_got_on;
static volatile uint32_t tb_start_ms;
static volatile uint32_t *tb_got_slot;
static uint32_t tb_got_orig_entry;
static unsigned tb_start_evt,tb_cancel_evt,tb_swallowed_s1,tb_bad_ticks;
static int tb_obj_cb(void*i,unsigned sz,void*d){
 (void)sz;const struct{uint32_t addr;const char*name;}*p=i;
 if(!p->name)return 0;
 static const char t[]="libObj.so";const char*a=p->name;
 for(;*a;a++){unsigned k=0;while(t[k]&&a[k]==t[k])k++;if(!t[k]){*(uint32_t*)d=p->addr;return 1;}}
 return 0;
}
static int tb_osal_rcv_hook(unsigned qid,void**msg_out,int timeout){
 unsigned q=qid&0x00ffffffu;
 if(!__atomic_load_n(&tb_got_on,__ATOMIC_ACQUIRE)||!tb_orig_rcv||q!=TB_QID_INPUT||!msg_out)
  return tb_orig_rcv(qid,msg_out,timeout);
 for(;;){
  int rc=tb_orig_rcv(qid,msg_out,timeout);
  if(!__atomic_load_n(&tb_got_on,__ATOMIC_ACQUIRE)||rc||!msg_out||!*msg_out)return rc;
  unsigned*w=(unsigned*)*msg_out;
  if(w[3]==TB_KEY_PASS_TAG){w[3]=0u;return rc;}
  if((w[0]==TB_KEY_S1||w[0]==0x1c000004u)&&!w[2])lb_shutter(0);
  if(w[0]==TB_KEY_S1||w[0]==TB_KEY_S2||w[0]==0x1c000004u||w[0]==0x1c000005u)lb_watch_kick();
  if(w[0]==TB_KEY_S2||w[0]==0x1c000005u){
   unsigned st=w[2]?1u:0u;
   lb_shutter(st);
   unsigned gs=gate.state;
   if(gs==CG_DOF){
    if(w[0]==TB_KEY_S2){
     unsigned expected=st?1u:2u;
     __atomic_compare_exchange_n(&ds_edge,&expected,st?2u:3u,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
    }
    return rc;
   }
   int swallow=0;
   if(gs==CG_ARMED){
    if(!__atomic_load_n(&tb_arm_ok,__ATOMIC_ACQUIRE))swallow=1;
    else if(st==1u){
     __atomic_store_n(&tb_start_ms,tb_now_ms(),__ATOMIC_RELEASE);
     __atomic_store_n(&tb_start_evt,1u,__ATOMIC_RELEASE);
    } else swallow=1;
   }
   else if(gs==CG_EXPOSING){if(st==1u&&w[0]==TB_KEY_S2)__atomic_store_n(&tb_cancel_evt,1u,__ATOMIC_RELEASE);swallow=1;}
   else if(gs==CG_RELEASING)swallow=1;
   if(swallow&&tb_free_msg){tb_free_msg(qid,*msg_out);*msg_out=0;continue;}
  } else if(w[0]==TB_KEY_S1&&w[2]==0u&&gate.state==CG_EXPOSING){
   __atomic_store_n(&tb_swallowed_s1,1u,__ATOMIC_RELEASE);
   if(tb_free_msg){tb_free_msg(qid,*msg_out);*msg_out=0;continue;}
  }
  return rc;
 }
}
static int tb_hook_install(void){
 if(__atomic_load_n(&tb_got_on,__ATOMIC_ACQUIRE)&&tb_orig_rcv)return 0;
 extern int dl_iterate_phdr(int(*)(void*,unsigned,void*),void*);
 uint32_t base=0;dl_iterate_phdr(tb_obj_cb,&base);
 if(!base)return -1;
 volatile uint32_t*rcv=(volatile uint32_t*)(uintptr_t)(base+TB_GOT_RCV);
 volatile uint32_t*fre=(volatile uint32_t*)(uintptr_t)(base+TB_GOT_FREE);
 uint32_t orig=*rcv,fv=*fre;
 if(orig<0x1000u)return -2;
 tb_orig_rcv=(tb_rcv_fn)(uintptr_t)orig;
 if(fv>=0x1000u)tb_free_msg=(tb_free_fn)(uintptr_t)fv;
 tb_got_slot=rcv;tb_got_orig_entry=orig;
 __atomic_store_n(&tb_got_on,1,__ATOMIC_RELEASE);
 *rcv=(uint32_t)(uintptr_t)&tb_osal_rcv_hook;
 mp_trace_f("tbhk",base,orig,(uint32_t)(uintptr_t)&tb_osal_rcv_hook);
 return 0;
}
static void tb_hook_remove(void){
 if(!__atomic_load_n(&tb_got_on,__ATOMIC_ACQUIRE))return;
 __atomic_store_n(&tb_got_on,0u,__ATOMIC_RELEASE);
 if(tb_got_slot&&*tb_got_slot==(uint32_t)(uintptr_t)&tb_osal_rcv_hook)*tb_got_slot=tb_got_orig_entry;
 tb_got_slot=0;
 tb_start_evt=0;tb_cancel_evt=0;tb_swallowed_s1=0;
}
/* ---- 定时/释放 ---- */
static unsigned tb_rel_sent,tb_rel_stage,tb_rel_ms,tb_busy,tb_armed_ms;
static void tb_idle_cleanup(void){
 if(tb_patched)tb_patch_apply(0);
 if(tb_busy){tb_busy=0;tb_opt_saved=0;uint32_t it=tb_item();if(it<V7_ITEM_COUNT)a7_v7_value[it]=0;}
 __atomic_store_n(&tb_arm_ok,0u,__ATOMIC_RELEASE);
 __atomic_store_n(&tb_start_evt,0u,__ATOMIC_RELEASE);
 __atomic_store_n(&tb_start_ms,0u,__ATOMIC_RELEASE);
 tb_bad_ticks=0;
 #if defined(A7_LUT_MENU) && defined(LB_WATCH)
 if(__atomic_load_n(&tb_got_on,__ATOMIC_ACQUIRE)&&!lb_is_on())tb_hook_remove();
 #else
 if(__atomic_load_n(&tb_got_on,__ATOMIC_ACQUIRE))tb_hook_remove();
 #endif
 if(__atomic_load_n(&tb_ds_ok,__ATOMIC_ACQUIRE))tb_ds_remove();
 if(tb_ble_shot){tb_ble_shot=0;ds_key(0x1c000005u,0);ds_key(0x1c000004u,0);}
}
static int tb_hold(void){tb_release_accepted=0;tb_rel_sent=0;tb_rel_stage=0;tb_rel_ms=0;tb_swallowed_s1=0;return 0;}
static int tb_release_raw(void){
 if(!ds_alloc||!ds_send)return -1;
 uint32_t*m=0;int rc=ds_alloc(TB_QID_RTOS_REL,(void**)&m,12u,100u);
 if(rc||!m)return rc?rc:-2;
 uint8_t*d=(uint8_t*)m;
 static const uint8_t pkt[12]={5,0,0x0f,0xd0,0,0,0,0,1,0,0,0};
 for(unsigned i=0;i<12u;i++)d[i]=pkt[i];
 rc=ds_send(TB_QID_RTOS_REL,m);
 if(rc&&tb_free_msg)tb_free_msg(TB_QID_RTOS_REL,m);
 return rc;
}
static int tb_key_state(uint32_t code,uint32_t state){
 if(!ds_alloc||!ds_send)return -1;
 uint32_t*m=0;int rc=ds_alloc(TB_QID_INPUT,(void**)&m,16u,100u);
 if(rc||!m)return rc?rc:-2;
 m[-1]=0u;m[0]=code;m[1]=0u;m[2]=state;m[3]=TB_KEY_PASS_TAG;
 rc=ds_send(TB_QID_INPUT,m);
 if(rc&&tb_free_msg)tb_free_msg(TB_QID_INPUT,m);
 return rc;
}
static int tb_release(void){
 uint32_t now=tb_now_ms();
 if(!tb_rel_sent){
  if(tb_patched)tb_patch_apply(0);
  if(tb_ble_shot){
   /* BLE 自动张（已切 MF 锁焦）：0ms 直发 stopCapture(4) 精准关门，并同步释放 BLE S2/S1 */
   int src=tb_stop_cap?tb_stop_cap(4):-1;
   (void)tb_key_state(0x1c000005u,0u);
   (void)tb_key_state(0x1c000004u,0u);
   tb_release_accepted=(tb_stop_cap!=0);
   mp_trace_f("tbrr",0xbu,(uint32_t)src,now);
  }else{
   int rrc=tb_release_raw();
   int krc=tb_key_state(TB_KEY_S2,0u);
   if(__atomic_exchange_n(&tb_swallowed_s1,0u,__ATOMIC_ACQ_REL))(void)tb_key_state(TB_KEY_S1,0u);
   tb_release_accepted=!rrc&&!krc;
   mp_trace_f("tbrr",(uint32_t)rrc,(uint32_t)krc,now);
  }
  tb_rel_sent=1u;tb_rel_stage=0u;tb_rel_ms=now;
  return 0;
 }
 if(tb_rel_stage==0u){
  if((uint32_t)(now-tb_rel_ms)>=80u){
   int cs=tb_capst?tb_capst():0;
   if(cs==3&&tb_release_accepted){
    /* The request has ended. Release UI hooks while the gate still
       owns capture, so USB and ordinary inputs are not held by NR. */
    if(tb_got_on)tb_hook_remove();
    if(tb_ds_ok)tb_ds_remove();
    return 0;
   }
   if(cs!=0&&tb_stop_cap){
    mp_trace_f("tbstop",(uint32_t)cs,1u,tb_rel_stage);
    (void)tb_stop_cap(1);tb_rel_stage=1u;tb_rel_ms=now;
   } else tb_rel_stage=4u;
  }
 } else if(tb_rel_stage==1u&&(uint32_t)(now-tb_rel_ms)>=30u){
  (void)tb_stop_cap(0);tb_rel_stage=2u;tb_rel_ms=now;
 } else if(tb_rel_stage==2u&&(uint32_t)(now-tb_rel_ms)>=30u){
  (void)tb_stop_cap(4);tb_rel_stage=4u;tb_rel_ms=now;
 }
 return 0;
}
static const struct timed_ops tb_ops={tb_bulb_ready,tb_hold,tb_release,tb_released};
static void tb_seq_abort(void){
 tb_rearm_opt=0;tb_rearm_pend=0;tb_seq_mode=0;tb_seq_step=0;tb_seq_wait=0;tb_fire_wait=0;tb_fire_retry=0;
 if(tb_auto_fire||tb_ble_shot){ds_key(0x1c000005u,0);ds_key(0x1c000004u,0);tb_auto_fire=0;tb_ble_shot=0;}
 tb_mf_restore(0);
}
static unsigned tb_arm_sec(unsigned opt,unsigned sec,int is_auto){
 if(opt==TB_OPT_OFF||opt>=TB_OPT_COUNT){
  tb_opt_saved=0;tb_seq_abort();
  if(gate.state!=CG_IDLE)cg_poll(&gate,tb_now_ms(),1);
  if(gate.state==CG_IDLE)tb_idle_cleanup();
  mp_trace_f("tbm",opt,gate.state,0);
  return TB_OPT_OFF;
 }
 if(gate.state!=CG_ARMED&&gate.state!=CG_IDLE){
  tb_msg_text="定时B门进行中，请稍候";tb_msg_ticks=30u;
  mp_trace_f("tbbusy",opt,gate.state,tb_opt_saved);
  return gate.state==CG_EXPOSING?tb_opt_saved:TB_OPT_OFF;
 }
 if(!sec){tb_opt_saved=0;tb_seq_abort();mp_trace_f("tbm",opt,gate.state,0);return TB_OPT_OFF;}
 if(gate.state==CG_ARMED){cg_poll(&gate,tb_now_ms(),1);if(tb_patched)tb_patch_apply(0);}
 if(gate.state==CG_IDLE){
  if(tb_hook_install()!=0){tb_seq_abort();tb_msg_text="定时B门后端未就绪";tb_msg_ticks=30u;mp_trace_f("tbe",opt,0x300u,sec);return TB_OPT_OFF;}
  if(tb_patch_apply(1)!=0){tb_idle_cleanup();tb_seq_abort();tb_msg_text="定时B门后端未就绪";tb_msg_ticks=30u;mp_trace_f("tbe",opt,0x301u,sec);return TB_OPT_OFF;}
  int rc=cg_arm(&gate,&tb_ops,sec);
  if(rc){tb_idle_cleanup();tb_seq_abort();tb_msg_text="请先切 M 档并将快门调至 BULB";tb_msg_ticks=30u;mp_trace_f("tbe",opt,(uint32_t)rc,sec);return TB_OPT_OFF;}
  __atomic_store_n(&tb_start_evt,0u,__ATOMIC_RELEASE);
  __atomic_store_n(&tb_cancel_evt,0u,__ATOMIC_RELEASE);
  __atomic_store_n(&tb_swallowed_s1,0u,__ATOMIC_RELEASE);
  __atomic_store_n(&tb_start_ms,0u,__ATOMIC_RELEASE);
  tb_bad_ticks=0;
  tb_armed_ms=tb_now_ms();
  __atomic_store_n(&tb_arm_ok,1u,__ATOMIC_RELEASE);
  tb_opt_saved=opt;tb_last_opt=opt;tb_rearm_pend=0;
  if(!is_auto){
   if(tb_mf_rest_wait)tb_mf_restore(1);
   tb_seq_mode=tb_cont_mode;tb_seq_step=0;tb_seq_wait=0;tb_auto_fire=0;tb_fire_wait=0;tb_fire_retry=0;tb_ble_shot=0;
   tb_rearm_opt=tb_cont_mode?opt:0u;
   ext_prefs_save();
  }else{
   tb_fire_wait=0;tb_fire_retry=0;tb_ble_shot=0;
   tb_rearm_opt=opt;
  }
 }
 mp_trace_f("tbm",opt,gate.state,sec);
 return opt;
}
static unsigned tb_menu_set(unsigned opt){
 if(opt==TB_OPT_OFF||opt>=TB_OPT_COUNT)return tb_arm_sec(TB_OPT_OFF,0u,0);
 unsigned base=tb_resolve_seconds(opt,opt==TB_OPT_CUSTOM?tb_custom():0u);
 if(!base)return tb_arm_sec(TB_OPT_OFF,0u,0);
 tb_seq_base_sec=base;
 unsigned first=(tb_cont_mode==3u)?tb_hdr_sec(base,0u):base;
 return tb_arm_sec(opt,first,0);
}
static void tb_tick(void){
 if(gate.state==CG_IDLE){
  tb_idle_cleanup();
  if(tb_mf_rest_wait){
   if(__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)||lp_closed(&s.power)||--tb_mf_rest_wait==0u)tb_mf_restore(1);
  }
  if(tb_rearm_pend&&!__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)&&!lp_closed(&s.power)&&!s.r.view_live){
   unsigned ro=tb_rearm_pend;tb_rearm_pend=0;
   unsigned next_sec=tb_seq_base_sec;
   if(tb_seq_mode==3u){   /* HDR 3 张：0(T/4) -> 1(T) -> 2(4T) -> 结束 */
    tb_seq_step++;
    if(tb_seq_step>=3u){tb_seq_abort();mp_trace_f("tbhdr",3u,0u,0u);return;}
    next_sec=tb_hdr_sec(tb_seq_base_sec,tb_seq_step);
   }else if(tb_seq_mode==2u){
    tb_seq_step++;
   }
   unsigned ns=tb_arm_sec(ro,next_sec,1);
   uint32_t ti=tb_item();if(ti<V7_ITEM_COUNT)a7_v7_value[ti]=(int16_t)ns;
   if(ns&&(tb_seq_mode==2u||tb_seq_mode==3u)){tb_mf_lock();tb_seq_wait=(tb_seq_mode==2u)?20u:15u;tb_auto_fire=0;}
   mp_trace_f("tbrearm",ro,ns,(tb_seq_mode<<8)|tb_seq_step);
  }
  return;
 }
 if(gate.state==CG_DOF){if(tb_patched)tb_patch_apply(0);return;}
 tb_busy=1;
 uint32_t now=tb_now_ms();
 if(__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)||lp_closed(&s.power)){
  tb_seq_abort();tb_mf_restore(1);
  int prc=cg_poll(&gate,now,1);
  if(prc==CG_ETIMEOUT)mp_trace_f("tbrelto",(uint32_t)prc,gate.state,now);
  if(gate.state==CG_IDLE)tb_idle_cleanup();
  return;
 }
 /* 星轨间隔 / HDR 3 张：在等待自动触发下一张期间，若用户按 MENU 开菜单则安全中止自动序列 */
 if(gate.state==CG_ARMED&&(tb_seq_wait||tb_auto_fire||tb_fire_wait)&&s.r.view_live){
  tb_seq_abort();
  mp_trace_f("tbseqm",0,0,0);
 }
 if(gate.state==CG_ARMED){
  int bad=0;
  if(!__atomic_load_n(&tb_arm_ok,__ATOMIC_ACQUIRE)||
     (uint32_t)(now-tb_armed_ms)>=TB_ARM_TIMEOUT_MS)bad=1;
  else if(!tb_armed_valid()){if(++tb_bad_ticks>=3u)bad=1;}
  else tb_bad_ticks=0;
  if(bad){
   tb_seq_abort();
   mp_trace_f("tbdis",(uint32_t)(now-tb_armed_ms),__atomic_load_n(&tb_ds_num,__ATOMIC_ACQUIRE),
              __atomic_load_n(&tb_ds_valid,__ATOMIC_ACQUIRE));
   cg_poll(&gate,now,1);tb_idle_cleanup();return;
  }
  /* 自动触发下一张（星轨间隔 / HDR 第 2、3 张）：已切 MF 锁焦防 AF-C 粘滞与跑焦，发真机实锤 BLE 快门码 0x1c000004/5，写卡忙自动重试最多 2 次 */
  if(tb_seq_wait){
   if(--tb_seq_wait==0u){ds_resolve();tb_auto_fire=1u;}
  }else if(tb_auto_fire==1u){
   if(ds_key(0x1c000004u,1)==0){tb_ble_shot=1u;tb_auto_fire=2u;}else tb_seq_abort();
  }else if(tb_auto_fire==2u){
   if(ds_key(0x1c000005u,1)==0)tb_auto_fire=3u;else tb_seq_abort();
  }else if(tb_auto_fire>=3u){
   if(++tb_auto_fire>=7u){ds_key(0x1c000005u,0);ds_key(0x1c000004u,0);tb_auto_fire=0;tb_ble_shot=0;tb_fire_wait=25u;}
  }else if(tb_fire_wait){
   if(--tb_fire_wait==0u){
    if(tb_fire_retry<2u){tb_fire_retry++;ds_resolve();tb_auto_fire=1u;mp_trace_f("tbretry",tb_fire_retry,tb_seq_mode,tb_seq_step);}
    else{mp_trace_f("tbretry",0xeeu,tb_seq_mode,tb_seq_step);tb_seq_abort();}
   }
  }
 }
 if(gate.state==CG_ARMED&&__atomic_exchange_n(&tb_start_evt,0u,__ATOMIC_ACQ_REL)){
  uint32_t ev=__atomic_exchange_n(&tb_start_ms,0u,__ATOMIC_ACQ_REL);
  tb_seq_wait=0;tb_fire_wait=0;tb_fire_retry=0;
  if(!tb_auto_fire)tb_ble_shot=0;
  tb_auto_fire=0;
  int rc=cg_press(&gate,now);
  /* 防止输入线程在 now 采样后 1~2ms 才写入 ev 造成 (now - started) 无符号下溢秒停 */
  if(!rc&&ev&&(int32_t)(now-ev)>=0)gate.started=ev;
  mp_trace_f("tbpr",(uint32_t)rc,gate.state,(tb_seq_mode<<8)|tb_seq_step);
 }
 if(gate.state==CG_EXPOSING){
  if(__atomic_exchange_n(&tb_cancel_evt,0u,__ATOMIC_ACQ_REL)){
   tb_seq_abort();
   cg_press(&gate,now);mp_trace_f("tbcancel",1,gate.state,now);
  }
 }
 unsigned prev_st=gate.state;
 int prc=cg_poll(&gate,now,0);
 if(prc==CG_ETIMEOUT){tb_seq_abort();mp_trace_f("tbrelto",(uint32_t)prc,gate.state,now);}
 if(gate.state==CG_IDLE){
  tb_idle_cleanup();
  if((prev_st==CG_EXPOSING||prev_st==CG_RELEASING)&&tb_seq_mode&&tb_rearm_opt){tb_rearm_pend=tb_rearm_opt;tb_rearm_opt=0;}
 }
}
static void tb_hook_poll(void){if(gate.state==CG_ARMED||gate.state==CG_EXPOSING||gate.state==CG_RELEASING){unsigned prev_st=gate.state;uint32_t now=tb_now_ms();int prc=cg_poll(&gate,now,0);if(prc==CG_ETIMEOUT){tb_seq_abort();mp_trace_f("tbrelto",(uint32_t)prc,gate.state,now);}if(gate.state==CG_IDLE){tb_idle_cleanup();if((prev_st==CG_EXPOSING||prev_st==CG_RELEASING)&&tb_seq_mode&&tb_rearm_opt){tb_rearm_pend=tb_rearm_opt;tb_rearm_opt=0;}}}}
#endif
#ifdef A7_DOF_BRACKET
/* ---- 机内一键对称景深包围(A7_DOF_BRACKET): 菜单「景深合成」选 每侧 K 张 (各2/3/5/10, 总 2K+1) 后菜单自动关闭,
 * 用户对好中间点按物理快门拍下中心帧, 随后本进程 100 ms 定时器非阻塞执行:
 *   近腿 NEAR 步进连拍 K 帧 -> FAR 静默回移 K 步 -> 远腿 FAR 步进连拍 K 帧 -> NEAR 静默回移 K 步(焦点回到中心, 结束)。
 * 全部在 UI 线程内完成, 无 fork。输入注入: 与原厂 libBTUtils SendEvtToInput 同款, 向 InfraInput 邮箱 0x007a0020 投递
 * 16 字节消息(msg[0]=键 msg[2]=状态 msg[3]=参数)。
 * 真机验证: BLE S1/S2(0x1c000004/5) 可重复触发快门, UM_CONNECTOR S1/S2 只触发首次; FAR(0x1c000009) 可重复驱动马达(放大居中可接受);
 * 物理快门检测: InfraInput::GetPhyKeyStatus 双键线 0x1f4+0xa7, 连续2次 rc==0 记按下+松开边沿触发, 布防 2s 跳过菜单关闭瞬态假信号
 * (trace_0507 验证: 按快门->dofdr->dofsh flag=1->自动帧2-5->dofend why=0)。
 * 物理键不经过 ViewSystem 输入桥, SD 卡不在 Linux 挂载表中(dofwt ffffffff). NEAR=0x1c00000a 真机未验证. ---- */
#ifndef DB_KEY_S1
#define DB_KEY_S1 0x1c000004u   /* KEY_BLE_HALF_SHUTTER: 单独验证 BLE 键是否支持重复拍摄 */
#endif
#ifndef DB_KEY_S2
#define DB_KEY_S2 0x1c000005u   /* KEY_BLE_SHUTTER */
#endif
#ifndef DB_KEY_FAR
#define DB_KEY_FAR 0x1c000009u  /* KEY_BLE_FAR (真机验证: 可重复驱动马达) */
#endif
#ifndef DB_KEY_NEAR
#define DB_KEY_NEAR 0x1c00000au /* KEY_BLE_NEAR (对称包围的接近方向, 真机未验证; 备用 UM 0x0a000027) */
#endif
#ifndef DB_KEY_JACK
#define DB_KEY_JACK 0u          /* 已证伪: JACK_REMOTE 不解决重复快门问题, 禁用 */
#endif
#ifndef DB_TAG
#define DB_TAG 0u               /* msg[-1] 发送方标签, 原厂取自上下文结构 +8, 未查明 */
#endif
#ifndef DB_MF_VAL
#define DB_MF_VAL 6             /* proc 17 对焦模式: 手动对焦=6 (v7_optval: AF-S 0, AF-A 1, AF-C 2, DMF 4, MF 6) */
#endif
#ifndef DB_WAIT2_TICKS
#define DB_WAIT2_TICKS 6u       /* 终档: 步进释放后 0.6s (含0.3s镜头稳定, 余量很小); E:8 已验证5帧全齐 */
#endif
#ifndef DB_S2_TICKS
#define DB_S2_TICKS 5u          /* 终档: S2 长按 0.5s, 相机排队就绪即拍 (E:8 已验证); 再短排队窗口可能不够 */
#endif
#ifndef DB_STEP_TICKS
#define DB_STEP_TICKS 25u       /* 对焦键按住时长 = 步幅S: 2.5s (用户指定; 2→5→8→15 递进验证); 去/回程同值 */
#endif
extern void*dlsym(void*,const char*);
static unsigned db_phase,db_rem,db_total,db_t,db_saved,db_err;
static unsigned db_down;    /* 已观察到物理快门按下 (rc==0 连续样本数), 等松开边沿触发 */
static unsigned db_leg;     /* 0=近腿连拍 1=远向静默回中心 2=远腿连拍 3=近向静默回中心(结束在0) */
static unsigned db_k;       /* 当前腿剩余帧/步数 */
static unsigned db_back;    /* 静默回程剩余步数 */
static unsigned db_kk;      /* 每侧张数 K (总张数 = 2K+1, 中心帧是用户的第 1 张) */
static void*db_ii;          /* InfraInput 单例 (GetInstance) */
static int(*db_pks)(void*,int,void*);   /* InfraInput::GetPhyKeyStatus */
static int db_prc1,db_prc2,db_pini;     /* 0x1f4 / 0xa7 上次 rc, 边沿记录用 */
#ifdef A7_DOF_SELFTEST   /* 仅模拟器: 常驻后约 8 s 自动发起一次 5 张序列 */
static unsigned db_st;
#define DB_ST_ALIVE() (db_st<80u)
#else
#define DB_ST_ALIVE() 0
#endif
static int db_mf0,db_ma0;
static int(*db_alloc)(uint32_t,void**,uint32_t,uint32_t);
static int(*db_send)(uint32_t,void*);
static int db_key(uint32_t key,uint32_t state){
  if(!db_alloc){db_alloc=(int(*)(uint32_t,void**,uint32_t,uint32_t))(uintptr_t)dlsym(0,"osal_valloc_msg_wait");db_send=(int(*)(uint32_t,void*))(uintptr_t)dlsym(0,"osal_snd_msg");
   mp_trace_f("dofsym",(uint32_t)(uintptr_t)db_alloc,(uint32_t)(uintptr_t)db_send,0);}
  if(!db_alloc||!db_send)return -1;
  uint32_t*m=0;int rc=db_alloc(0x007a0020u,(void**)&m,16,1);
  if(rc||!m)return rc?rc:-2;
  for(unsigned i=0;i<4;i++)m[i]=0;
  m[-1]=DB_TAG;m[0]=key;m[2]=state;
  rc=db_send(0x007a0020u,m);
  mp_trace_f("dofk",key,state,(uint32_t)rc);
  return rc;
}
static void db_finish(unsigned why){   /* 任何出口: 先释放所有可能按下的键, 再恢复设置 */
  db_key(DB_KEY_S2,0);db_key(DB_KEY_S1,0);db_key(DB_KEY_FAR,0);db_key(DB_KEY_NEAR,0);if(DB_KEY_JACK)db_key(DB_KEY_JACK,0);
  if(db_saved){pm_set(17,db_mf0);pm_set(240,db_ma0);db_saved=0;}
  mp_trace_f("dofend",why,db_rem,db_total);db_phase=0;
}
static uint32_t db_item(void){
  static uint32_t it=0xffffffffu;
  if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="景深合成";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
  return it;
}
static void db_request(unsigned opt){   /* opt: 0 关(中止), 1..4 = 每侧 2/3/5/10 张 (总张数 = 2K+1) */
  if(!opt){if(db_phase)db_finish(3);return;}
  if(db_phase||opt>4u)return;
  static const unsigned ktab[5]={0u,2u,3u,5u,10u};
  unsigned k=ktab[opt];db_kk=k;   /* 先载入局部变量 (zig 0.17 误编译规避) */
  db_total=db_rem=2u*k+1u;db_phase=1;db_t=0;db_err=0;db_down=0;db_pini=0;db_leg=0;db_k=0;db_back=0;
  mp_trace_f("dofgo",db_total,db_kk,0);
  s1_exit();   /* 半按键让相机真正离开菜单模式, 单纯 close_page 会被相机重新打开 */
}
static void db_tick(void){
#ifdef A7_DOF_SELFTEST
  if(!db_phase&&db_st<80u&&++db_st==80u)db_request(1);
#endif
  if(!db_phase)return;
  db_t++;
  if(db_phase>=2&&s.r.view_live){db_finish(1);return;}   /* 菜单被再次打开 = 用户按了 MENU: 中止 */
  switch(db_phase){
   case 1:   /* 等菜单关闭, 记下设置, 切 MF 并关 MF 辅助放大 */
    if(s.r.view_live){if(db_t>50u)db_finish(2);break;}
    if(db_t<5u)break;
    {int a=pm_get(17,&db_mf0),b=pm_get(240,&db_ma0);mp_trace_f("dofsv",(uint32_t)db_mf0,(uint32_t)db_ma0,(uint32_t)(a&&b));
     if(!a||!b){db_finish(4);break;}
     db_saved=1;pm_set(17,DB_MF_VAL);pm_set(240,0);}
    db_phase=7;db_t=0;break;
   case 7:   /* 等物理快门: 轮询 InfraInput::GetPhyKeyStatus 两条键线 0x1f4(KEY_TACT_FOCUS)/0xa7(KEY_TACT_CAP),
              * rc 变化即强制记录(dofe1/dofe2); 布防 2s 后, 连续 2 次 rc==0 记按下, 松开边沿触发 */
    if(!db_ii){
     void*(*gi)(void)=(void*(*)(void))(uintptr_t)dlsym(0,"_ZN10InfraInput11GetInstanceEv");
     db_pks=(int(*)(void*,int,void*))(uintptr_t)dlsym(0,"_ZN10InfraInput15GetPhyKeyStatusEiP21_InfraInputPhyKeyData");
     if(gi)db_ii=gi();
     mp_trace_f("dofii",(uint32_t)(uintptr_t)db_ii,(uint32_t)(uintptr_t)db_pks,0);
    }
    if(db_ii&&db_pks){
     uint8_t o1[64],o2[64];for(unsigned k=0;k<sizeof o1;k++)o1[k]=0;for(unsigned k=0;k<sizeof o2;k++)o2[k]=0;
     int rc1=db_pks(db_ii,0x1f4,o1),rc2=db_pks(db_ii,0xa7,o2);
     if(!db_pini){db_pini=1;db_prc1=rc1;db_prc2=rc2;mp_trace_f("dofb1",(uint32_t)rc1,(uint32_t)rc2,0);}
     if(rc1!=db_prc1){mp_trace_f("dofe1",(uint32_t)rc1,db_t,*(uint32_t*)o1);db_prc1=rc1;}
     if(rc2!=db_prc2){mp_trace_f("dofe2",(uint32_t)rc2,db_t,*(uint32_t*)o2);db_prc2=rc2;}
     int dwn=(rc1==0||rc2==0);
     if(db_t<20u){if(dwn)mp_trace("dofa",db_t,(uint32_t)rc1,(uint32_t)rc2);}   /* 布防期: 只记样本 */
     else{
      if(db_t==20u)mp_trace_f("dofam",0,0,0);
      if(dwn){if(db_down<3u)db_down++;if(db_down==2u)mp_trace_f("dofdr",(uint32_t)rc1,(uint32_t)rc2,db_t);}
      else{if(db_down>=2u){   /* 松开边沿: 用户的中心点照片算第 1 帧, 之后 近腿->远向回程->远腿->近向回程(结束在0) */
       db_down=0;db_rem--;db_leg=0;db_k=db_kk;
       mp_trace_f("dofsh",db_total-db_rem,db_rem,1);
       mp_trace_f("dofsp",db_kk,0,0);
       db_phase=5;db_t=0;break;}
      db_down=0;}
     }
    }
    if(db_t>=6000u)db_finish(10);   /* 10 分钟未按快门: 中止 */
    break;
   case 2: if(db_t>=DB_WAIT2_TICKS){if(db_key(DB_KEY_S1,1)){db_finish(5);break;}db_phase=3;db_t=0;}break;   /* 稳定+写卡窗口 (步进已与写卡并行) */
   case 3: if(db_t>=3u){if(db_key(DB_KEY_S2,1)){db_finish(6);break;}db_phase=4;db_t=0;}break;
   case 4: if(db_t>=DB_S2_TICKS){db_key(DB_KEY_S2,0);db_key(DB_KEY_S1,0);db_rem--;db_k--;mp_trace_f("dofsh",db_total-db_rem,db_rem,db_leg);db_phase=5;db_t=0;}break;
   case 5:   /* 四条腿的步进决策: 帧一释放就立刻步进(与写卡并行); 回程腿也在本相位串行推进 */
    if(db_leg==0u){
     if(db_k){if(db_key(DB_KEY_NEAR,1)){db_finish(11);break;}db_phase=6;db_t=0;}
     else{db_leg=1;db_back=db_kk;mp_trace_f("dofrt",db_back,0,0);if(db_key(DB_KEY_FAR,1)){db_finish(7);break;}db_phase=8;db_t=0;}
    }else if(db_leg==1u){
     if(db_back){if(db_key(DB_KEY_FAR,1)){db_finish(7);break;}db_phase=8;db_t=0;}
     else{db_leg=2;db_k=db_kk;mp_trace_f("doffa",db_k,0,0);if(db_key(DB_KEY_FAR,1)){db_finish(7);break;}db_phase=6;db_t=0;}
    }else if(db_leg==2u){
     if(db_k){if(db_key(DB_KEY_FAR,1)){db_finish(7);break;}db_phase=6;db_t=0;}
     else{db_leg=3;db_back=db_kk;mp_trace_f("dofrn",db_back,0,0);if(db_key(DB_KEY_NEAR,1)){db_finish(11);break;}db_phase=8;db_t=0;}
    }else{
     if(db_back){if(db_key(DB_KEY_NEAR,1)){db_finish(11);break;}db_phase=8;db_t=0;}
     else db_finish(0);   /* 结束在中心 0 */
    }
   break;
   case 6: if(db_t>=DB_STEP_TICKS){db_key(DB_KEY_FAR,0);db_key(DB_KEY_NEAR,0);db_phase=2;db_t=0;}break;
   case 8: if(db_t>=DB_STEP_TICKS){db_key(DB_KEY_FAR,0);db_key(DB_KEY_NEAR,0);db_back--;mp_trace("dofrb",db_back,0,0);db_phase=9;db_t=0;}break;   /* 静默回程: 只步进不拍, 与去程同按住时长 */
   case 9: if(db_t>=3u){db_phase=5;db_t=0;}break;
   default: db_finish(8);break;
  }
}
#endif
#ifdef A7_DOF_PROBE
/* focus-stack semantics probe: read the focus/interval procs, try one relative step, run the intervalometer
 * and watch for a frame-done signal. Emulator first; every write is traced and restored. */
static const int dof_procs[]={17,9,296,297,156,299,529,531,536,463};
static unsigned dof_phase,dof_tick,dof_last463,dof_lastlive,dof_mf,dof_frames,dof_step,dof_lastcount,dof_idle;
static int dof_orig17,dof_orig9,dof_orig529,dof_orig531,dof_orig297,dof_orig532,dof_orig530;
/* v8 timed director: the camera has no readable per-frame signal (pm procs, /log, /tmp stay flat; SD is not mounted in
 * Linux), so the series is timed from the burst-start edge (view_live 1->0). Interval = the camera's own interval
 * setting (3 s on this body, measured from EXIF of the 30-frame series); one focus step lands between frames. */
#define DOF_INTERVAL_MS 3000u
/* v12: the in-process "front door" found in libInfraRemote.so (static functions, no this):
 *   MrpwDeviceManager::SendSyncSetPropValEvt(uint16 prop, uint32 value)  -> focus step, prop 0xD2D1
 *   MrpwDeviceManager::SendSyncControlEvt(uint16 code, int16 value)     -> shutter, 0xD2C1 half / 0xD2C2 full
 *   MrpwDeviceManager::GetCapturedInfo()                                -> frame-done flag
 * Everything runs in a forked child (dlopen of an uninitialised lib may crash); the parent only reads 12-byte words. */
extern void*dlopen(const char*,int);extern void*dlsym(void*,const char*);
static long wait4_(long pid,int*st,long opt);   /* defined with the raw-syscall helpers below */
typedef int(*dof_setprop_t)(uint16_t,uint32_t);typedef int(*dof_ctrl_t)(uint16_t,int16_t);typedef int(*dof_cap_t)(void);
static void dof_nap(long ms){struct{long s,ns;}ts={ms/1000,(ms%1000)*1000000L};tsc(162,(long)&ts,0,0);}
static void dof_child(int wfd){
 uint32_t o[3];
 /* v17: one job - switch the camera's interval shooting (proc 529) off again; probes left it on (30 frames per press). */
 int v=0;int ok=pm_get(529,&v);
 o[0]=30;o[1]=(uint32_t)v;o[2]=(uint32_t)ok;tsc(4,wfd,(long)o,12);
 pm_set(529,0);dof_nap(800);
 v=0;ok=pm_get(529,&v);
 o[0]=31;o[1]=(uint32_t)v;o[2]=(uint32_t)ok;tsc(4,wfd,(long)o,12);
 o[0]=0xdead;o[1]=0;o[2]=0;tsc(4,wfd,(long)o,12);
 tsc(248,0,0,0);for(;;);
}
static void dof_run_child(void){
 int fds[2];if(tsc(42,(long)fds,0,0)<0){mp_trace_f("dofc2",0xfffe,0,0);return;}
 long pid=tsc(2,0,0,0);
 if(pid<0){mp_trace_f("dofc2",0xffff,(uint32_t)(-pid),0);return;}
 if(pid==0){tsc(6,fds[0],0,0);dof_child(fds[1]);tsc(248,0,0,0);for(;;);}
 tsc(6,fds[1],0,0);
 uint32_t o[3];unsigned got=0;
 for(int t=0;t<60&&got<12u*24u;t++){
  struct{int fd;short ev,rev;}pf={fds[0],1,0};
  if(tsc(168,(long)&pf,1,200)<=0)continue;
  long n=tsc(3,fds[0],(long)((uint8_t*)o+got),(long)(12-got));if(n<=0)break;
  got+=(unsigned)n;
  while(got>=12u){mp_trace_f("dofc2",o[0],o[1],o[2]);got-=12u;o[0]=o[1]=o[2]=0;}
 }
 tsc(6,fds[0],0,0);
 int st=0;tsc(37,pid,9,0);wait4_(pid,&st,0);
 mp_trace_f("dofc2",0xfff0,(uint32_t)st,got);
}
static void dof_probe_start(void){
 dof_phase=1;dof_tick=0;
 mp_trace_f("dofp",pm_ready(),0,0);
}
static void dof_probe_tick(void){
 if(!dof_phase)return;
 dof_tick++;
 if(dof_phase==1&&dof_tick==5){mp_trace_f("dofarm",0,0,0);dof_run_child();mp_trace_f("dofe",0,0,0);dof_phase=0;}   /* 15 s: time to plug USB back in; PC Remote needs the link */
}
#endif
static int fa_alt(uint32_t idx){   /* focus area: the camera keeps two settings with this name; in AF-C the stock menus use AfAreaContrastdetectAF (process 252, has Lock-on AF) */
 if(idx!=V7_FA_ITEM)return 0;int fm=0;return pm_get(17,&fm)&&fm==2;
}
static int item_proc(uint32_t idx){return fa_alt(idx)?252:(int)v7_proc_id[idx];}
static int opt_lo(uint32_t idx,unsigned i){return fa_alt(idx)?v7_fa_lo[i]:v7_optval[v7_items[idx].ofirst+i];}
static int opt_hi(uint32_t idx,unsigned i){return fa_alt(idx)?v7_fa_hi[i]:v7_opthi[v7_items[idx].ofirst+i];}
static int opt_wr(uint32_t idx,unsigned i){return fa_alt(idx)?v7_fa_wr[i]:v7_optval[v7_items[idx].ofirst+i];}   /* value written for an option, -1 = cannot be selected */
static int pm_read_item(uint32_t idx){   /* option index of the camera's current value, -1 = unknown or not a stock enum */
 int proc=item_proc(idx);if(proc<0)return -1;
 int pv=0;int ok=pm_get(proc,&pv);
 const struct v7_item*it=&v7_items[idx];
 if(ok)for(unsigned i=0;i<it->ocount;i++){int lo=opt_lo(idx,i);if(lo>=0&&pv>=lo&&pv<=opt_hi(idx,i))return(int)i;}
 if(proc==18){   /* focus area (phase detect): Wide reads back as no known value; 8..10 and 11..29 are positions of Zone and Flexible Spot */
  mp_trace("pmf",(uint32_t)pv,idx,(uint32_t)ok);
  if(ok&&pv>=8&&pv<=10)return 1;if(ok&&pv>=11&&pv<=29)return 3;return 0;}
 if(!(pmu_seen[idx>>5]&(1u<<(idx&31u)))){pmu_seen[idx>>5]|=1u<<(idx&31u);mp_trace_f("pmu",idx,(uint32_t)pv,(uint32_t)ok);}   /* once per item: the raw value the camera reports when it matches no option */
 return -1;
}
void v7_real_load(void){   /* quick page open: show what the camera really has */
 for(unsigned q=0;q<V7_QUICK_COUNT;q++){uint32_t idx=a7_quick_idx[q];if(item_proc(idx)<0)continue;int ri=pm_read_item(idx);
  mp_trace("pmr",idx,(uint32_t)ri,(uint32_t)item_proc(idx));
  if(ri>=0)a7_v7_value[idx]=(int16_t)ri;else if(pm_ready())a7_v7_value[idx]=(int16_t)v7_items[idx].ocount;}   /* unknown value shows as a dash */
}
static void pm_verify_tick(void){   /* a moment after a change: show the value the camera really took (it may refuse a greyed-out option) */
 if(!s.pm_pend)return;if(s.pm_wait>0&&--s.pm_wait>0)return;
 uint32_t idx=s.pm_pend_item-1u;s.pm_pend=0;
 int ri=pm_read_item(idx);mp_trace_f("pmv",idx,(uint32_t)ri,s.pm_pend_cand);if(item_proc(idx)==18||item_proc(idx)==252)pm_snap("snapA");
 a7_v7_value[idx]=(int16_t)(ri>=0?ri:(int)v7_items[idx].ocount);
 if(ri==(int)s.pm_pend_cand)s.pm_hint_item=0;else{s.pm_hint_item=idx+1u;s.pm_hint=s.pm_pend_cand;}   /* refused: the next press moves on from the refused option */
 draw(0,s.v7_selected,0xffffffffu,0);
}
/* ---- pages: tab 0 = quick grid (3x3), tabs 1..5 = categories (lists of A7_LIST_ROWS rows over the items of one group), tab 6 = stock menu (not wired yet) ---- */
static const struct v7_group*cur_group(void){if(a7_rail==0||a7_rail>V7_CAT_COUNT)return 0;const struct v7_cat*ct=&v7_cats[a7_rail-1u];return &v7_groups[ct->gfirst+(a7_group%ct->gcount)];}
static unsigned list_total(void){const struct v7_group*g=cur_group();return g?g->icount:0u;}
static unsigned list_rows(void){if(a7_pick.on)return pk_rows();if(a7_rail==6u)return 1u;unsigned t=list_total();return t>a7_top?(t-a7_top>A7_LIST_ROWS?A7_LIST_ROWS:t-a7_top):0u;}
static uint32_t cur_item(void){   /* item index under the highlight, 0xffffffff if none */
 if(a7_rail==0)return a7_quick_idx[s.v7_selected<V7_QUICK_COUNT?s.v7_selected:0u];
 const struct v7_group*g=cur_group();unsigned r=s.v7_selected;if(!g||r>=list_rows())return 0xffffffffu;return g->ifirst+a7_top+r;}
static void v7_load_visible(void){   /* read the camera's values for what is on screen */
 if(a7_rail==0){v7_real_load();return;}
 const struct v7_group*g=cur_group();if(!g)return;
 for(unsigned r=0;r<list_rows();r++){uint32_t idx=g->ifirst+a7_top+r;if(item_proc(idx)<0)continue;int ri=pm_read_item(idx);
  if(ri>=0)a7_v7_value[idx]=(int16_t)ri;else if(pm_ready())a7_v7_value[idx]=(int16_t)v7_items[idx].ocount;}
 if(s.v7_selected>=list_rows())s.v7_selected=0;
}
static int v7_live_one(uint32_t idx){   /* re-read one item; 1 when the value shown for it changed */
 if(item_proc(idx)<0)return 0;int ri=pm_read_item(idx);int nv=ri>=0?ri:(pm_ready()?(int)v7_items[idx].ocount:(int)a7_v7_value[idx]);
 if(nv==(int)a7_v7_value[idx])return 0;a7_v7_value[idx]=(int16_t)nv;return 1;}
static void v7_live_tick(void){   /* every 10th timer tick (about 1 s): a value changed elsewhere (a dial, the original menu) shows up on the page; redrawn only when something differs */
 if(++s.live_div<10u)return;s.live_div=0;
 if(s.pm_pend||s.stock_gate_until||a7_pick.on||stock_page_up())return;
 int ch=0;
 if(a7_rail==0){for(unsigned q=0;q<V7_QUICK_COUNT;q++)ch|=v7_live_one(a7_quick_idx[q]);}
 else{const struct v7_group*g=cur_group();if(!g)return;for(unsigned r=0;r<list_rows();r++)ch|=v7_live_one(g->ifirst+a7_top+r);}
 if(ch){mp_trace("live",a7_rail,s.v7_selected,0);draw(0,s.v7_selected,0xffffffffu,0);}
}
static uint8_t v7_quick_guided;
static void v7_select(uint32_t q){if(a7_pick.on){if(pk_row(q)){draw(0,s.v7_selected,0xffffffffu,0);mp_trace("sel",q,0,0);}return;}unsigned lim=a7_rail==0?V7_QUICK_COUNT:list_rows();if(q>=lim)return;v7_quick_guided=0;s.v7_selected=q;draw(0,q,0xffffffffu,0);mp_trace("sel",q,0,0);}
static void v7_move(int d){   /* list: highlight one row up / down, scrolling and wrapping */
 unsigned total=list_total();if(!total)return;
 int a=(int)(a7_top+(s.v7_selected<A7_LIST_ROWS?s.v7_selected:0u))+d;if(a<0)a=(int)total-1;if(a>=(int)total)a=0;
 if((unsigned)a<a7_top)a7_top=(unsigned)a;else if((unsigned)a>=a7_top+A7_LIST_ROWS)a7_top=(unsigned)a-(A7_LIST_ROWS-1u);
 s.v7_selected=(unsigned)a-a7_top;v7_load_visible();draw(0,s.v7_selected,0xffffffffu,0);mp_trace("mv",a7_top,s.v7_selected,total);
}
static void v7_group_step(int d){   /* list: previous / next group of the category */
 if(a7_rail==0||a7_rail>V7_CAT_COUNT)return;
 unsigned n=v7_cats[a7_rail-1u].gcount;a7_group=(a7_group%n+(d>0?1u:n-1u))%n;a7_top=0;s.v7_selected=0;
 v7_load_visible();draw(0,0,0xffffffffu,0);mp_trace("grp",a7_rail,a7_group,n);
}
static void v7_rail_set(uint32_t r){   /* switch page (rail entry) */
 if(r>6u)return;
 pk_close();   /* any page change leaves the option list */
 if((s.qe_mode==1u&&r==0u)||(s.qe_mode==2u&&r!=0u))s.qe_mode=0;   /* leaving the page of a pick cancels it */
 a7_rail=r;a7_group=0;a7_top=0;s.v7_selected=0;s.pm_pend=0;s.pm_hint_item=0;
 v7_load_visible();draw(0,0,0xffffffffu,0);mp_trace("rail",r,0,0);
}
#ifdef A7_DOF_SWH
/* ---- 焦点记忆（A/B 双焦点闭环召回，复用已验证的 setFocusWaterHousing + getFocusDistance） ---- */
static int fmem_dist[2]={-1,-1};
static unsigned fmem_on,fmem_t,fmem_n,fmem_stuck,fmem_saved,fmem_slot;
static int fmem_target,fmem_d0,fmem_dprev,fmem_mf0,fmem_ma0;
static char fmem_msg[64];
static uint32_t fmem_item(void){
 static uint32_t it=0xffffffffu;
 if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="焦点记忆";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
 return it;
}
static void fmem_fmt(const char*pre,int dist,const char*suf){
 unsigned o=0;
 while(*pre&&o<52u)fmem_msg[o++]=*pre++;
 if(dist>=0){char d[10];unsigned n=0,v=(unsigned)dist;do{d[n++]=(char)('0'+v%10u);v/=10u;}while(v&&n<10u);while(n&&o<58u)fmem_msg[o++]=d[--n];}
 while(*suf&&o<62u)fmem_msg[o++]=*suf++;
 fmem_msg[o]=0;
#ifdef A7_TIMED_BULB
 tb_msg_text=fmem_msg;tb_msg_ticks=35u;
#endif
}
static void fmem_stop(int ok){
 if(fmem_saved){pm_set(17,fmem_mf0);pm_set(240,fmem_ma0);fmem_saved=0;}
 int cur=(ds_dist)?ds_dist():-1;
 mp_trace_f("fmdone",(uint32_t)ok,(uint32_t)cur,(uint32_t)fmem_target);
 fmem_on=0;
 fmem_fmt(fmem_slot?"已回到焦点B (刻度 ":"已回到焦点A (刻度 ",cur,")");
 if(s.page.report.active&&s.v7.status)draw(0,s.v7_selected,0xffffffffu,0);
}
static void fmem_tick(void){
 if(!fmem_on)return;
 if(ds_phase||lp_closed(&s.power)||__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)){fmem_stop(0);return;}
 fmem_t++;
 if(fmem_t==1u){
  int cur=ds_dist?ds_dist():-1;
  if(cur<0){fmem_stop(0);return;}
  int diff=fmem_target-cur;
  if(diff>=-DS_DEADBAND&&diff<=DS_DEADBAND){fmem_stop(1);return;}
  if(fmem_n>=25u||fmem_stuck>=2u){fmem_stop(1);return;}
  unsigned ad=(unsigned)(diff<0?-diff:diff);
  unsigned arg1=1u;
  if(ad>=28u)arg1=4u;
  else if(ad>=8u)arg1=2u;
  int dir=diff>0?DS_FAR_ARG2:DS_NEAR_ARG2;
  fmem_d0=cur;fmem_dprev=cur;fmem_n++;
  (void)ds_swh((signed char)arg1,dir);
  mp_trace_f("fmstep",fmem_n,(uint32_t)cur,(arg1<<8)|(uint32_t)dir);
  return;
 }
 int d=ds_dist?ds_dist():-1;
 int done=0;
 if(d>=0){
  if(d!=fmem_d0&&d==fmem_dprev)done=1;
  if(d==fmem_d0&&fmem_t>=DS_WALL_TICKS){fmem_stuck++;done=1;}
  fmem_dprev=d;
 }
 if(fmem_t>=DS_POLL_MAX)done=1;
 if(done){if(d!=fmem_d0)fmem_stuck=0;fmem_t=0;}
}
static unsigned fmem_menu_set(unsigned opt){
 if(!opt||opt>4u){if(fmem_on)fmem_stop(0);return 0;}
 ds_resolve();
 if(!ds_dist){fmem_fmt("镜头距离接口未就绪",-1,"");return 0;}
 unsigned slot=(opt==3u||opt==4u)?1u:0u;
 if(opt==1u||opt==3u){
  int cur=ds_dist();
  if(cur<0){fmem_fmt("未检测到支持距离回读的镜头",-1,"");return 0;}
  fmem_dist[slot]=cur;
  mp_trace_f("fmsv",slot,(uint32_t)cur,0);
  fmem_fmt(slot?"已记焦点B (刻度 ":"已记焦点A (刻度 ",cur,")");
  return 0;
 }
 if(fmem_dist[slot]<0){fmem_fmt(slot?"请先记录焦点B":"请先记录焦点A",-1,"");return 0;}
 if(ds_phase||gate.state!=CG_IDLE){fmem_fmt("拍摄进行中，请稍候",-1,"");return 0;}
 if(!ds_swh){fmem_fmt("镜头驱动未就绪",-1,"");return 0;}
 if(!fmem_saved&&pm_get(17,&fmem_mf0)&&pm_get(240,&fmem_ma0)){fmem_saved=1;pm_set(17,DS_MF_VAL);pm_set(240,0);}
 fmem_slot=slot;fmem_target=fmem_dist[slot];fmem_on=1;fmem_t=0;fmem_n=0;fmem_stuck=0;
 fmem_fmt(slot?"正在回到焦点B (目标 ":"正在回到焦点A (目标 ",fmem_target,")");
 mp_trace_f("fmgo",slot,(uint32_t)fmem_target,0);
 (void)schedule();
 return 0;
}
#endif
/* ---- 一键场景预设（保持当前 / 星空模式 / 景深微距 / 扫街人文） ---- */
#ifdef A7_LUT_MENU
static uint32_t lut_item(void);
static unsigned lb_menu_set(unsigned opt);
#endif
#ifdef A7_BULB14
static uint32_t b14_item(void);
static unsigned b14_menu_set(unsigned opt);
#endif
#ifdef A7_DOF_CAMNAME
static uint32_t nm_item(void);
static unsigned nm_menu_set(unsigned opt);
#endif
static uint32_t scene_item(void){
 static uint32_t it=0xffffffffu;
 if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="场景预设";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
 return it;
}
static unsigned scene_apply(unsigned opt){
 if(!opt||opt>3u)return 0;
 if(opt==1u){   /* 星空模式：先切原厂(RAW&JPEG/关防抖/关长曝降噪/MF/静音开)，再开14位RAW；胶片保持不变 */
  if(pm_ready()){pm_set(469,1);pm_set(279,1);pm_set(42,1);pm_set(17,6);pm_set(55,0);}
#ifdef A7_BULB14
  {uint32_t bi=b14_item();unsigned v=b14_menu_set(1);if(bi<V7_ITEM_COUNT)a7_v7_value[bi]=(int16_t)v;}
#endif
#ifdef A7_TIMED_BULB
  tb_msg_text="已切星空：14位RAW/MF/关防抖";tb_msg_ticks=35u;
#endif
 }else if(opt==2u){   /* 景深微距：RAW&JPEG + 精细步幅(2) + 景深前缀命名 + 关14位RAW + 关静音 */
  if(pm_ready()){pm_set(469,1);pm_set(55,1);}
#ifdef A7_DOF_SWH
  ds_step_opt=0u;
  {uint32_t si=ds_step_item();if(si<V7_ITEM_COUNT)a7_v7_value[si]=0;}
#endif
#ifdef A7_DOF_CAMNAME
  {uint32_t ni=nm_item();unsigned v=nm_menu_set(1);if(ni<V7_ITEM_COUNT)a7_v7_value[ni]=(int16_t)v;}
#endif
#ifdef A7_BULB14
  {uint32_t bi=b14_item();unsigned v=b14_menu_set(0);if(bi<V7_ITEM_COUNT)a7_v7_value[bi]=(int16_t)v;}
#endif
#ifdef A7_TIMED_BULB
  ext_prefs_save();
  tb_msg_text="已切微距：RAW/精细步幅/关静音";tb_msg_ticks=35u;
#endif
 }else if(opt==3u){   /* 扫街人文：关14位RAW + 防抖开 + AF-C + 关静音 + B门归单张；胶片保持不变 */
#ifdef A7_BULB14
  {uint32_t bi=b14_item();unsigned v=b14_menu_set(0);if(bi<V7_ITEM_COUNT)a7_v7_value[bi]=(int16_t)v;}
#endif
  if(pm_ready()){pm_set(279,0);pm_set(17,2);pm_set(55,1);}
#ifdef A7_TIMED_BULB
  tb_cont_mode=0u;tb_seq_abort();
  {uint32_t ci=tb_cont_item();if(ci<V7_ITEM_COUNT)a7_v7_value[ci]=0;}
  ext_prefs_save();
  tb_msg_text="已切扫街：AF-C/防抖开";tb_msg_ticks=35u;
#endif
 }
 v7_load_visible();
 mp_trace_f("scngo",opt,0,0);
 return 0;   /* 用完即归「保持当前」，避免误导状态 */
}
static void v7_write_opt(uint32_t idx,uint32_t q,unsigned cand){   /* make option cand of item idx the value: stock settings are applied to the camera (and read back by pm_verify_tick), EXT items stay display only */
 if(idx>=V7_ITEM_COUNT)return;
 int proc=item_proc(idx);
 if(proc>=0&&pm_ready()){
  int pv=opt_wr(idx,cand);if(pv<0)return;
  if(proc==18||proc==252)pm_snap("snapB");
  pm_set(proc,pv);s.pm_pend=1;s.pm_pend_item=idx+1u;s.pm_pend_cand=cand;s.pm_wait=5;
  mp_trace_f("pmw",idx,(uint32_t)proc,(uint32_t)pv);
 }
#ifdef A7_LUT_MENU
 if(idx==lut_item())cand=lb_menu_set(cand);
#endif
#ifdef A7_DOF_BRACKET
  if(idx==db_item()){db_request(cand);cand=0;}   /* 一次性动作: 显示值始终回到「关」 */
#endif
#ifdef A7_DOF_SWH
  if(idx==ds_item()){ds_request(cand);cand=0;}   /* 闭环直驱景深包围: 触发后显示值归「关」 */
  else if(idx==ds_step_item()){ds_step_opt=cand<=2u?cand:1u;cand=ds_step_opt;ext_prefs_save();mp_trace_f("dsstp",ds_step_opt,ds_cur_arg1(),0);}
  else if(idx==fmem_item()){cand=fmem_menu_set(cand);}
#endif
  if(idx==scene_item()){cand=scene_apply(cand);}
#ifdef A7_WIFI5G
  if(idx==w5g_item())cand=w5g_menu_set(cand);
#endif
#ifdef A7_BULB14
  if(idx==b14_item())cand=b14_menu_set(cand);
#endif
#ifdef A7_DOF_CAMNAME
  if(idx==nm_item())cand=nm_menu_set(cand);
#endif
#ifdef A7_TIMED_BULB
  if(idx==tb_item())cand=tb_menu_set(cand);
  else if(idx==tb_cont_item()){
   tb_cont_mode=cand<=3u?cand:0u;cand=tb_cont_mode;
   tb_rearm_opt=(tb_cont_mode&&tb_opt_saved)?tb_opt_saved:0u;
   if(!tb_cont_mode)tb_seq_abort();
   ext_prefs_save();
   mp_trace_f("tbcont",tb_cont_mode,tb_rearm_opt,0);
  }
  else if(idx==tb_sec_item()){
   if(cand<TB_CUSTOM_COUNT){
    tb_sec_saved=cand;
    ext_prefs_save();
    if(tb_opt_saved==TB_OPT_CUSTOM&&gate.state==CG_ARMED){
     unsigned ns=tb_menu_set(TB_OPT_CUSTOM);
     uint32_t ti=tb_item();if(ti<V7_ITEM_COUNT)a7_v7_value[ti]=(int16_t)ns;
    }
   }
  }
#endif
  if(idx==aud_item())cand=aud_menu_set(cand);
 a7_v7_value[idx]=(int16_t)cand;
#ifdef A7_BULB14_SELFTEST
 if(q==0xffffffffu)return; /* headless boot, no graphics yet */
#endif
 draw(0,q,0xffffffffu,0);mp_trace("adj",q,cand,v7_items[idx].ocount);
}
static void v7_adjust_dir(int d){   /* next / previous option of the highlighted item (dial) */
 uint32_t idx=cur_item();if(idx==0xffffffffu)return;
 uint32_t q=s.v7_selected;const struct v7_item*it=&v7_items[idx];
 unsigned n=it->ocount;if(!n)return;
 unsigned cur=(s.pm_hint_item==idx+1u)?s.pm_hint:(unsigned)a7_v7_value[idx];if(cur>=n)cur=d>0?n-1u:0u;
 unsigned cand=(cur+(d>0?1u:n-1u))%n;
 if(item_proc(idx)>=0&&pm_ready())for(unsigned tr=0;tr<n&&opt_wr(idx,cand)<0;tr++)cand=(cand+(d>0?1u:n-1u))%n;   /* skip options that cannot be selected (Lock-on AF) */
 v7_write_opt(idx,q,cand);
}
/* ---- option picker: an enum item with more than 3 options opens its options as a list page (OK, or a second touch on the highlighted row / cell). Dials and arrows
 * move the highlight, left / right turn pages, OK or a tap on a row chooses, MENU or a tap on the current tab goes back. The choice is written by v7_write_opt, the
 * same path as the dial; the list logic is option_pick.c, the drawing graphics.c (update_pick). ---- */
static void pick_sync(void){   /* marks for the renderer: options of the visible rows the camera cannot be set to */
 if(!a7_pick.on)return;
 uint32_t idx=a7_pick.item;int ctl=item_proc(idx)>=0&&pm_ready();
 for(unsigned r=0;r<PK_ROWS;r++)a7_pick.blocked[r]=ctl&&a7_pick.top+r<a7_pick.n&&opt_wr(idx,a7_pick.top+r)<0;
}
static void pick_open(uint32_t idx){
 unsigned v=(unsigned)a7_v7_value[idx];
#ifdef A7_TIMED_BULB
 if(idx==tb_item()&&v==0u&&tb_last_opt>0u&&tb_last_opt<TB_OPT_COUNT)v=tb_last_opt;   /* 记忆上次定时B门档位，按确认一键复用 */
#endif
 if(!pk_open(idx,v7_items[idx].ocount,v))return;
 draw(0,s.v7_selected,0xffffffffu,0);mp_trace_f("pick",idx,a7_pick.cur,a7_pick.n);
}
static void pick_cancel(void){pk_close();draw(0,s.v7_selected,0xffffffffu,0);mp_trace_f("pkcan",0,0,0);}
static void pick_choose(void){   /* the highlighted option; the current one again is only a way back */
 uint32_t idx=a7_pick.item;unsigned cand=a7_pick.cur;int same=cand==(unsigned)a7_v7_value[idx];
#ifdef A7_LUT_MENU
 /* Selecting Custom again is the command to switch to the other slot. */
 if(same&&cand==LUT_OPT_CUSTOM&&idx==lut_item())same=0;
#endif
 if(!same&&item_proc(idx)>=0&&pm_ready()&&opt_wr(idx,cand)<0){mp_trace("pkno",idx,cand,0);return;}   /* marked 不可选: stay in the list */
 pk_close();mp_trace_f("pkok",idx,cand,same);
 if(same)draw(0,s.v7_selected,0xffffffffu,0);else v7_write_opt(idx,s.v7_selected,cand);
}
static void pick_page(int d){if(d<0?a7_pick.top>0u:a7_pick.top+PK_ROWS<a7_pick.n){pk_page(d);draw(0,s.v7_selected,0xffffffffu,0);}}   /* the strip buttons, shown only where there is a page */
static void pick_key(unsigned k,unsigned st){   /* k as in mp_v7_key: 1 up, 2 down, 3 OK, 4 MENU, 5 right, 6 left, 10..13 control wheel and rear dial */
 if(k==10u||k==12u||(st==2u&&k==2u))pk_step(1);
 else if(k==11u||k==13u||(st==2u&&k==1u))pk_step(-1);
 else if(st==2u&&k==5u)pk_page(1);
 else if(st==2u&&k==6u)pk_page(-1);
 else if(st==2u&&k==3u){pick_choose();return;}
 else if(st==2u&&k==4u){pick_cancel();return;}
 else return;
 draw(0,s.v7_selected,0xffffffffu,0);mp_trace("pkmv",a7_pick.cur,a7_pick.top,a7_pick.n);
}
static int v7_open_page(uint32_t idx){   /* the item's own stock page by registered view name (v7_item_view), 0 when it has none or the API is missing */
 const char*vn=idx<V7_ITEM_COUNT?v7_item_view[idx]:0;
 if(!vn||!s.a.stock_open||s.stock_pg_n0)return 0;
 s.stock_pg_n0=banks_count();mp_trace_f("stkpg",idx,s.stock_pg_n0,0);
 if(!mp_stock_open_named(s.a.stock_open,vn,19)){s.stock_pg_n0=0;return 0;}
 return 1;}
static void v7_open_stock(void){   /* hand over to the stock menu: give view 0xAA back to the stock factory, close our view (the camera re-creates 0xAA at once, now as the stock menu), take the entry again after 3 s for the next MENU press */
 if(s.stock_gate_until&&now_s()<s.stock_gate_until)return;
 if(!hijack_stock_menu(2)){mp_trace_f("stkno",s.stock_orig_mod,0,0);return;}
 s.stock_gate_until=now_s()+3u;mp_trace_f("stkgo",s.stock_orig_mod,s.stock_orig_fac,a7_rail);
 close_page(0);
}
#if defined(A7_LUT_PROBE) || defined(A7_LUT_BLIND) || defined(A7_LUT_MENU) || defined(A7_DOF_PROBE)
static long tsc6(long n,long a,long b,long c,long d,long e,long f){register long r0 __asm__("r0")=a;register long r1 __asm__("r1")=b;register long r2 __asm__("r2")=c;register long r3 __asm__("r3")=d;register long r4 __asm__("r4")=e;register long r5 __asm__("r5")=f;register long r7 __asm__("r7")=n;__asm__ volatile("svc 0":"+r"(r0):"r"(r0),"r"(r1),"r"(r2),"r"(r3),"r"(r4),"r"(r5),"r"(r7):"memory","cc");return r0;}
/* wait4 has four arguments: r3 (the rusage pointer) must be 0, or the kernel writes 72 bytes wherever the compiler left a pointer (it zeroed the caller's stack in one build layout) */
static long wait4_(long pid,int*st,long opt){return tsc6(114,pid,(long)(uintptr_t)st,opt,0,0,0);}
#endif
#ifdef A7_LUT_PROBE
/* ---- read-only survey of the CamCore hardware LUT (build flag A7_LUT_PROBE, see LUT_EVAL.md and lut_probe.c): reads the 8 bank windows, logs every change and, once per
 * boot, steps the creative style through its main values and puts it back. The windows are read by a forked child (a bus error kills only the child, a stalled read
 * costs one timeout), the child uses raw system calls only. Nothing is ever written to the LUT. ---- */
#define LP_BASE 0xF3000000u   /* register base of the CamCore instance that writes the LUT; taken from the emulator run of the same av-cam.bin, NOT yet confirmed on the camera */
#define LP_SURVEY "/tmp/a7r_lut_survey.bin"
static struct lut_probe g_lp;static int g_lp_on;
static void lp_child(int wfd){   /* forked child: map the register page range and copy control, status and the 8 windows into the pipe; exits by itself */
 static const uint16_t off[8]={0x0,0x200,0x300,0x400,0x500,0x600,0x700,0x800},len[8]={300,240,240,192,200,160,160,128};
 long fd=tsc(5,(long)"/dev/mem",0x101000,0);   /* O_RDONLY|O_SYNC */
 if(fd<0)tsc(248,2,0,0);
 volatile uint32_t*m=(volatile uint32_t*)tsc6(192,0,0x3000,1,1,fd,(long)((LP_BASE+0x15000u)>>12));   /* mmap2(PROT_READ, MAP_SHARED) of base+0x15000 .. +0x18000 */
 if((unsigned long)m>=0xfffff000ul)tsc(248,3,0,0);
 uint32_t out[2+LP_BYTES/4];unsigned o=2;
 out[0]=m[0xd40/4];out[1]=m[0xd44/4];   /* write control, status */
 for(unsigned b=0;b<8;b++)for(unsigned k=0;k<len[b]/4u;k++)out[o++]=m[(0x2000u+off[b])/4u+k];
 unsigned done=0;while(done<sizeof out){long n=tsc(4,wfd,(long)((uint8_t*)out+done),(long)(sizeof out-done));if(n<=0)break;done+=(unsigned)n;}
 tsc(248,0,0,0);
}
static int lp_read_windows(uint8_t*dst){
 int fds[2];if(tsc(42,(long)fds,0,0)<0){mp_trace_f("lutfk",0xfffe0000u,0,0);return 0;}   /* pipe failed */
 long pid=tsc(2,0,0,0);   /* fork */
 if(pid<0){tsc(6,fds[0],0,0);tsc(6,fds[1],0,0);mp_trace_f("lutfk",0xffff0000u|((uint32_t)(-pid)&0xffffu),0,0);return 0;}   /* fork failed: the errno in the low half (12 = out of memory) */
 if(pid==0){tsc(6,fds[0],0,0);lp_child(fds[1]);tsc(248,0,0,0);for(;;);}
 tsc(6,fds[1],0,0);
 uint32_t in[2+LP_BYTES/4];unsigned got=0;
 for(int t=0;t<20&&got<sizeof in;t++){   /* up to 1 s in 50 ms polls */
  struct{int fd;short ev,rev;}pf={fds[0],1,0};
  if(tsc(168,(long)&pf,1,50)<=0)continue;
  long n=tsc(3,fds[0],(long)((uint8_t*)in+got),(long)(sizeof in-got));
  if(n<=0)break;got+=(unsigned)n;
 }
 tsc(6,fds[0],0,0);
 int st=0;
 if(got<sizeof in){tsc(37,pid,9,0);wait4_(pid,&st,1);mp_trace_f("lutfk",(uint32_t)st,got,0);return 0;}   /* the child died or hung: its wait status (signal) is the answer */
 wait4_(pid,&st,0);
 static uint32_t seen;if(!seen){seen=1;mp_trace_f("lutrg",in[0],in[1],(uint32_t)st);}   /* write control, status, child status: once */
 for(unsigned i=0;i<LP_BYTES;i++)dst[i]=((uint8_t*)(in+2))[i];
 return 1;
}
static int lp_get_style(int*v){return pm_get(40,v);}
static void lp_set_style(int v){pm_set(40,v);}
static void lp_save(uint32_t tag,uint32_t style,uint32_t hash,const uint8_t*t){
 uint32_t hdr[4]={0x3156534cu,tag,style,hash};   /* "LSV1" */
 long fd=tsc(5,(long)LP_SURVEY,0x441,0644);   /* O_WRONLY|O_CREAT|O_APPEND */
 if(fd<0)return;
 tsc(4,fd,(long)hdr,16);tsc(4,fd,(long)t,LP_BYTES);tsc(6,fd,0,0);
}
static const struct lut_io lp_io={lp_read_windows,lp_get_style,lp_set_style,mp_trace_f,lp_save};
static void lp_start(void){   /* first page open after the boot */
 int st[LP_MAX_STYLES];unsigned n=0;
 for(unsigned i=0;i<V7_ITEM_COUNT&&!n;i++)if(v7_proc_id[i]==40){const struct v7_item*it=&v7_items[i];for(unsigned k=0;k<it->ocount&&k<13u&&n<LP_MAX_STYLES;k++){int v=v7_optval[it->ofirst+k];if(v>=0)st[n++]=v;}}
 long fd=tsc(5,(long)LP_SURVEY,0x241,0644);if(fd>=0)tsc(6,fd,0,0);   /* O_TRUNC: a new survey file per boot */
 lut_probe_init(&g_lp,&lp_io,st,n);g_lp_on=1;mp_trace_f("lutst",n,(uint32_t)MP_BUILD,0);
}
#endif
#if defined(A7_LUT_BLIND) || defined(A7_LUT_MENU)
/* ---- blind-write test of the CamCore LUT (build flag A7_LUT_BLIND, see lut_blind.c and LUT_EVAL.md section 9): writes uniform tables with the RTOS's own sequence
 * (control = 1, 8 bank copies, control = 0), samples the control register in a tight loop and kicks the creative style at the end. Every access to the registers is done
 * by a forked child that uses raw system calls only. The tables are lost at the next camera restart. ---- */
#define LB_BASE0 0xF3000000u
#define LB_BASE1 0xF3100000u
#ifdef LB_DEBUG
#define LBDB(a,b,c) mp_trace_q("lutdb",(a),(b),(c))   /* emulator debugging of the fork helper (no fsync, so the timing stays close to the real build) */
#else
#define LBDB(a,b,c) ((void)0)
#endif
#ifndef LB_SAMPLE_N
#define LB_SAMPLE_N 20000u   /* register reads per sample (2 per round): about 20-40 ms on the camera; the emulator needs a much smaller number (its MMIO is slow) */
#endif
static struct lut_blind g_lb;static int g_lb_on;
static volatile uint32_t*lb_map(unsigned bi,int rw){   /* child only */
 long fd=tsc(5,(long)"/dev/mem",rw?0x101002:0x101000,0);   /* O_RDWR or O_RDONLY, plus O_SYNC */
 if(fd<0)tsc(248,2,0,0);
 volatile uint32_t*m=(volatile uint32_t*)tsc6(192,0,0x3000,rw?3:1,1,fd,(long)(((bi?LB_BASE1:LB_BASE0)+0x15000u)>>12));
 tsc(6,fd,0,0);
 if((unsigned long)m>=0xfffff000ul)tsc(248,3,0,0);
 return m;
}
static void lb_child_write(int wfd,unsigned bi,const uint32_t*tab){
 static const uint16_t off[8]={0x0,0x200,0x300,0x400,0x500,0x600,0x700,0x800},len[8]={300,240,240,192,200,160,160,128};
 volatile uint32_t*m=lb_map(bi,1);unsigned o=0;
 m[0xd40/4]=1;                                   /* write control on, as 0x63cbe204(base, 1) */
 for(unsigned b=0;b<8;b++)for(unsigned k=0;k<len[b]/4u;k++)m[(0x2000u+off[b])/4u+k]=tab[o++];
 m[0xd40/4]=0;
 uint32_t rb[3]={m[0x2000/4],m[0x2000/4+1],m[0x2000/4+2]};   /* what window 0 reads back (not the table on the real camera) */
 tsc(4,wfd,(long)rb,12);tsc(248,0,0,0);
}
static void lb_child_sample(int wfd,unsigned bi,const uint32_t*unused){
 (void)unused;volatile uint32_t*m=lb_map(bi,0);
 uint32_t n1=0,chg=0,so=0,last=m[0xd40/4];
 for(unsigned i=0;i<LB_SAMPLE_N;i++){uint32_t c=m[0xd40/4],st=m[0xd44/4];n1+=c&1u;if(c!=last){chg++;last=c;}so|=st;}
 uint32_t out[3]={n1,chg,so};tsc(4,wfd,(long)out,12);tsc(248,0,0,0);
}
static int lb_run(void(*child)(int,unsigned,const uint32_t*),unsigned bi,const uint32_t*tab,uint32_t out[3]){   /* fork, collect 3 words from the pipe (1 s limit) */
 LBDB(1,bi,0);
 int fds[2];if(tsc(42,(long)fds,0,0)<0){mp_trace_f("lutfk",0xfffe0000u,0,0);return 0;}
 LBDB(2,(uint32_t)fds[0],(uint32_t)fds[1]);
 long pid=tsc(2,0,0,0);
 if(pid<0){tsc(6,fds[0],0,0);tsc(6,fds[1],0,0);mp_trace_f("lutfk",0xffff0000u|((uint32_t)(-pid)&0xffffu),0,0);return 0;}
 if(pid==0){tsc(6,fds[0],0,0);child(fds[1],bi,tab);tsc(248,0,0,0);for(;;);}
 LBDB(3,(uint32_t)pid,0);
 tsc(6,fds[1],0,0);
 unsigned got=0;
 for(int t=0;t<20&&got<12;t++){struct{int fd;short ev,rev;}pf={fds[0],1,0};if(tsc(168,(long)&pf,1,50)<=0)continue;long n=tsc(3,fds[0],(long)((uint8_t*)out+got),(long)(12-got));if(n<=0)break;got+=(unsigned)n;}
 tsc(6,fds[0],0,0);
 LBDB(4,got,0);
 int st=0;
 if(got<12){tsc(37,pid,9,0);wait4_(pid,&st,1);mp_trace_f("lutfk",(uint32_t)st,got,0);return 0;}
 wait4_(pid,&st,0);LBDB(5,(uint32_t)st,0);return 1;
}
static int lb_write_table(unsigned bi,const uint32_t*w,uint32_t rb[3]){return lb_run(lb_child_write,bi,w,rb);}
#ifdef LB_SAMPLER   /* shortcut: the register sampler stalled the emulator in the non-debug build (cause not found), so the camera build leaves it out; rebuild with --define LB_SAMPLER to try it */
static int lb_sample(unsigned bi,uint32_t out[3]){return lb_run(lb_child_sample,bi,0,out);}
#else
static int lb_sample(unsigned bi,uint32_t out[3]){(void)bi;(void)out;(void)lb_child_sample;return 0;}
#endif
static int lb_get_style(int*v){return pm_get(40,v);}
static void lb_set_style(int v){pm_set(40,v);}
static void lb_redraw(void){draw(0,s.v7_selected,0xffffffffu,0);}
static const struct lb_io lb_io={lb_write_table,lb_sample,lb_get_style,lb_set_style,mp_trace_f,lb_redraw};
static void lb_write_banks(volatile uint32_t*m,const uint32_t*t){   /* 8 banks, each at its own offset, 0x100 apart after bank 0 */
 static const uint16_t off[8]={0x0,0x200,0x300,0x400,0x500,0x600,0x700,0x800},len[8]={300,240,240,192,200,160,160,128};
 m[0xd40/4]=1;for(unsigned k=0,o=0;k<8;k++)for(unsigned j=0;j<len[k]/4u;j++)m[(0x2000u+off[k])/4u+j]=t[o++];m[0xd40/4]=0;
}
static const uint32_t*lb_keep_table(void){return g_lb.tint_table?g_lb.tint_table:g_lb.words;}   /* the script filled words[] with the cast (or with the step's real table) */
#ifdef LB_WATCH
/* gate watcher (build flag LB_WATCH, together with LB_RESIDENT): one forked child stays alive at nice 19 and polls the gate register (base+0x15d40) of both CamCore instances. The camera's
 * own LUT update holds it at 1 while it copies; when it falls back to 0 the child writes the cast again at once. A rewrite every LB_FB_US is the safety net. Events go through a shared page
 * and are traced by the timer tick (lutwt). Uses nanosleep(10ms) between polls (was sched_yield spin before 2026-12-14 optimization). */
#ifndef LB_FB_US
#define LB_FB_US 2000000u   /* 方案A已有 S1/S2 0µs 门控紧盯，保底放宽至 2s，避免 20ms 盲写撞进 42MP ISP 读表撕裂出 1-2px 红线 */
#endif
#ifndef LB_FB_LUMA_US
#define LB_FB_LUMA_US 3000000u   /* 相机不能自己抄表时，带亮度偏移的表 3s 稀少保底：RC3 用当时的星空暗红表(ΔY=-50)实机证实取景零扫描线且成片零白横纹 */
#endif
#ifndef LB_WATCH_IDLE_US
#define LB_WATCH_IDLE_US 10000u /* nominal 10 ms; actual rate depends on kernel ticks */
#endif
#ifndef LB_WATCH_HOT_US
#define LB_WATCH_HOT_US 3000000u /* 半按 S1 / 按下 S2 / 门控跳变后 3s 内切回 0µs 零延迟紧盯 */
#endif
#ifndef LB_GATE_WAIT_US
#define LB_GATE_WAIT_US 100000u
#endif
#include "lut_watch.h"
static struct lb_wshare *g_ws;
static long g_ws_pid;
static unsigned g_ws_tail,g_ws_n,g_ws_failures,g_ws_neutral_error;
static uint32_t g_ws_start;
static uint32_t lb_fb_for_table(const uint32_t*t){
 for(unsigned i=0;i<LB_POINTS;i++)if(t[i]&0x007f0000u)return LB_FB_LUMA_US>LB_FB_US?LB_FB_LUMA_US:LB_FB_US;
 return LB_FB_US;
}
static uint32_t lb_now_us(void){struct{long s,ns;}t={0,0};tsc(263,1,(long)&t,0);return (uint32_t)t.s*1000000u+(uint32_t)t.ns/1000u;}
static int lb_is_on(void){return g_lb_on?1:0;}
static void lb_fault_stop(void){
 struct lb_wshare *w=LW_GET(&g_ws);
 if(w)LW_SET(&w->stop,LB_STOP);
}
static void lb_watch_kick(void){
 struct lb_wshare *w=LW_GET(&g_ws);
 if(w)__atomic_fetch_add(&w->kicks,1u,__ATOMIC_RELEASE);
}
static void lb_shutter(unsigned held){
 struct lb_wshare *w=LW_GET(&g_ws);
 if(w)LW_SET(&w->shutter,held);
}
#ifdef LB_WATCH_SELFTEST   /* emulator only: play the camera's update (gate held for 20 ms, then zeros) and read window 0 back */
static void lb_child_camsim(int wfd,unsigned bi,const uint32_t*unused){
 (void)unused;volatile uint32_t*m=lb_map(bi,1);uint32_t z[3]={0,0,0};
 m[0xd40/4]=1;uint32_t t=lb_now_us();while(lb_now_us()-t<20000u);
 for(unsigned k=0;k<LB_WORDS;k++)m[0x2000/4+k]=0;m[0xd40/4]=0;   /* the camera rewrites every point, not just the window's first bytes */
 tsc(4,wfd,(long)z,12);tsc(248,0,0,0);
}
static void lb_child_peek(int wfd,unsigned bi,const uint32_t*unused){
 (void)unused;volatile uint32_t*m=lb_map(bi,0);uint32_t o[3]={m[0x2000/4],m[0x20c0/4],m[0x2100/4]};   /* bank 0 slot 0, bank 1 slot 0, slot 16: 0 / 0x7a04 / 0x7a0f in the warm table */
 tsc(4,wfd,(long)o,12);tsc(248,0,0,0);
}
#endif
#include "lut_worker.inc"
#endif
#ifdef LB_RESIDENT
/* resident rewrite (build flag LB_RESIDENT): after the script has ended the cast is written again on every timer tick (100 ms), also when the menu page is closed, so that
 * the camera's own rewrites (at the shutter, at a style change) are put right within 0.1 s. In-process mapping, one per CamCore instance: the forked children had shown
 * that mapping and writing are safe. shortcut: no fault isolation here; upgrade to a child process if the camera ever dies in this path. */
static volatile uint32_t*g_lb_pm[2];static int g_lb_pm_tried;static unsigned g_lb_kn,g_lb_div;
static void lb_pm_open(void){
 if(g_lb_pm_tried)return;g_lb_pm_tried=1;
 long fd=tsc(5,(long)"/dev/mem",0x101002,0);if(fd<0){mp_trace_f("lutkp",0xdead0001u,0,0);return;}
 for(unsigned b=0;b<2;b++){long m=tsc6(192,0,0x3000,3,1,fd,(long)(((b?LB_BASE1:LB_BASE0)+0x15000u)>>12));if((unsigned long)m<0xfffff000ul)g_lb_pm[b]=(volatile uint32_t*)m;}
 mp_trace_f("lutkp",0xc0de0000u|(g_lb_pm[0]?1u:0u)|(g_lb_pm[1]?2u:0u),0,0);
}
static void lb_pm_write(unsigned b,const uint32_t*t){volatile uint32_t*m=g_lb_pm[b];if(m)lb_write_banks(m,t);}
#define LB_KEEPING() (g_lb_on&&lut_blind_done(&g_lb))
static void lb_keep(void){
#ifdef LB_WATCH
 if(!LB_KEEPING()||lp_closed(&s.power)||s.r.phase!=MP_RESIDENT||LW_GET(&s.stop_requested)){
  if(s.r.phase==MP_HOLD_PINNED)lr_set(0);
  if(lp_closed(&s.power)||s.r.phase==MP_HOLD_PINNED)lb_stop_watch(LB_STOP);
  else lb_reap();
  return;
 }
#else
 if(!LB_KEEPING()||lp_closed(&s.power))return;
#endif
#ifdef LB_WATCH
#ifdef A7_TIMED_BULB
 /* Focus stacking and noise reduction remove the input hook; the keeper needs it for the
  * next shutter press. A release may have passed unseen meanwhile. */
 if(gate.state!=CG_RELEASING&&!__atomic_load_n(&tb_got_on,__ATOMIC_ACQUIRE)&&!tb_hook_install())lb_shutter(0);
#endif
 lb_watch_tick();
#else
 if(++g_lb_div%5u)return;
 lb_pm_open();lb_pm_write(0,lb_keep_table());lb_pm_write(1,lb_keep_table());
#endif
 if(++g_lb_kn%100u==1u)mp_trace_f("lutkp",g_lb_kn,s.r.view_live,g_lb.tint_word);   /* about every 10 s */
}
#endif
#ifdef A7_LUT_MENU
/* menu-driven LUT (build flag A7_LUT_MENU with LB_RESIDENT, optionally LB_WATCH): the 硬件LUT色彩 item writes the chosen table and the keeper holds it against the
 * camera's own rewrites; 原厂 stops the keeper and leaves a neutral table. Sleep/shutdown resets to 原厂 (power_ui_step). Only explicit user changes persist. */
#ifndef LB_RESIDENT
#error "A7_LUT_MENU needs LB_RESIDENT (the keeper is what holds the table after the write)"
#endif
static unsigned g_lut_opt;
static unsigned lut_boot_done;
static unsigned g_lut_slot;   /* 0 or 1: which custom LUT file slot is loaded (only meaningful when g_lut_opt==LUT_OPT_CUSTOM) */
static uint32_t g_lut_item=0xffffffffu;
static uint32_t g_lut_custom_buf[2][405];   /* 双缓冲：防切换自定义双槽时子进程读到半更新表 */
static unsigned g_lut_custom_idx;
static unsigned g_lut_msg_ticks;
static char g_lut_name[36];   /* description read from /setting/a7r_lutN.name */
static unsigned g_lut_name_slot=0xffffffffu;   /* which slot's name is cached */
#define LUT_CUSTOM_FILE "/tmp/a7r_lut.bin"   /* legacy session path; persistent copy lives in /setting */
#define LUT_CUSTOM_PERSIST "/setting/a7r_lut.bin"
#define LUT_CUSTOM0_PERSIST "/setting/a7r_lut0.bin"   /* slot 0 (new, preferred) */
#define LUT_CUSTOM1_PERSIST "/setting/a7r_lut1.bin"   /* slot 1 (new) */
#define LUT_OPT_PERSIST "/setting/a7r_lut_opt"
#define LUT_IO tsc
#include "lut_setting.h"
#undef LUT_IO
static unsigned lut_saved=~0u,lut_restoring,lut_save_error;
static unsigned lb_menu_load_slot(unsigned slot){
 const char*path = slot ? LUT_CUSTOM1_PERSIST : LUT_CUSTOM0_PERSIST;
 uint8_t b[1621];long fd=tsc(5,(long)(uintptr_t)path,0,0);
 if(fd<0 && !slot){fd=tsc(5,(long)(uintptr_t)LUT_CUSTOM_PERSIST,0,0);}   /* slot 0 falls back to legacy path */
 if(fd<0 && !slot){fd=tsc(5,(long)(uintptr_t)LUT_CUSTOM_FILE,0,0);}      /* then /tmp session path */
 if(fd<0){mp_trace_f("lutmc",slot?4:0,0,0);g_lut_msg_ticks=30;return 0;}
 long n=tsc(3,fd,(long)(uintptr_t)b,sizeof b);tsc(6,fd,0,0);
 if(n!=1620){mp_trace_f("lutmc",slot?5:1,(uint32_t)n,0);g_lut_msg_ticks=30;return 0;}
 unsigned nxt=g_lut_custom_idx^1u;
 uint32_t*dst=g_lut_custom_buf[nxt];
 for(unsigned i=0;i<405;i++)dst[i]=(uint32_t)b[i*4]|(uint32_t)b[i*4+1]<<8|(uint32_t)b[i*4+2]<<16|(uint32_t)b[i*4+3]<<24;
 if(!lut_custom_valid(dst,405)){mp_trace_f("lutmc",slot?6:2,0,0);g_lut_msg_ticks=30;return 0;}
 g_lut_custom_idx=nxt;
 mp_trace_f("lutmc",slot?7:3,dst[0],0);
 return LUT_OPT_CUSTOM;
}
static unsigned lb_menu_load_custom(void){
 /* If already on custom, toggle to the other slot; otherwise load the slot pre-set by boot hook (or 0) */
 if(g_lut_opt==LUT_OPT_CUSTOM){
  unsigned other = g_lut_slot ^ 1u;
  unsigned r = lb_menu_load_slot(other);
  if(r==LUT_OPT_CUSTOM){g_lut_slot = other; return r;}
  return LUT_OPT_CUSTOM;
 }
 unsigned r = lb_menu_load_slot(g_lut_slot);
 if(r!=LUT_OPT_CUSTOM && g_lut_slot){r = lb_menu_load_slot(0); if(r==LUT_OPT_CUSTOM) g_lut_slot=0;}   /* slot 1 missing: fall back to slot 0 */
 return r;
}
static void lb_menu_load_name(unsigned slot){
 if(g_lut_name_slot==slot)return;
 g_lut_name_slot=slot;g_lut_name[0]=0;
 const char*path = slot ? "/setting/a7r_lut1.name" : "/setting/a7r_lut0.name";
 long fd=tsc(5,(long)(uintptr_t)path,0,0);
 if(fd<0 && !slot)fd=tsc(5,(long)(uintptr_t)"/setting/a7r_lut.name",0,0);
 if(fd<0)return;
 long n=tsc(3,fd,(long)(uintptr_t)g_lut_name,32);tsc(6,fd,0,0);
 if(n>0&&n<=32)g_lut_name[n]=0;else g_lut_name[0]=0;
}
static uint32_t lut_item(void){
 if(g_lut_item>=0xfffffffeu){g_lut_item=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="硬件LUT色彩";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){g_lut_item=i;break;}}}
 return g_lut_item;
}
static void lb_menu_stop(void){
#ifdef LB_WATCH
 lr_set(0);
 lb_stop_watch(lp_closed(&s.power)?LB_STOP:LB_NEUTRAL);
#endif
 g_lb_on=0;
#ifdef A7_TIMED_BULB
 if(gate.state==CG_IDLE&&__atomic_load_n(&tb_got_on,__ATOMIC_ACQUIRE))tb_hook_remove();
#endif
#ifndef LB_WATCH
 uint32_t rb[3];lb_write_table(0,lut_menu_table(0),rb);lb_write_table(1,lut_menu_table(0),rb);
#endif
}
static unsigned lb_menu_set(unsigned opt){
 if(lut_item()>0xfffffffeu)return opt;
 if(opt==LUT_OPT_CUSTOM){opt=lb_menu_load_custom();if(opt!=LUT_OPT_CUSTOM)return g_lut_opt;}   /* no import yet: keep both hardware cast and UI value, say so in the hint row */
 g_lut_opt=opt;g_lut_slot=(opt==LUT_OPT_CUSTOM)?g_lut_slot:0u;
 unsigned key=opt|(g_lut_slot<<8);
 if(!lut_restoring && key!=lut_saved){
  if(lut_setting_save(opt,g_lut_slot)){lut_saved=key;lut_save_error=0;}
  else{lut_saved=~0u;lut_save_error=30;}
 }
 if(!opt){lb_menu_stop();mp_trace_f("lutmo",0,0,0);return 0;}
 const uint32_t*t=opt==LUT_OPT_CUSTOM?g_lut_custom_buf[g_lut_custom_idx]:lut_menu_table(opt);
 lut_blind_adopt(&g_lb,t);g_lb_on=1;
#ifdef LB_WATCH
 g_ws_neutral_error=g_ws_failures=0;
 if(g_ws_pid && LW_GET(&g_ws->stop)==LB_RUN){
  lb_publish(t);
  lb_watch_kick();
 }
#else
 uint32_t rb[3];lb_write_table(0,t,rb);lb_write_table(1,t,rb);
 mp_trace_f("lutmo",opt,rb[0],0);
#endif
 return opt;
}
static void lb_menu_reset(void){
 if(!g_lut_opt)return;
 g_lut_opt=0;uint32_t idx=lut_item();if(idx<V7_ITEM_COUNT)a7_v7_value[idx]=0;
 lb_menu_stop();mp_trace_f("lutmo",0,0,1);
}
#endif
#endif
#ifndef LB_RESIDENT
#define lb_keep() ((void)0)
#define LB_KEEPING() 0
#endif
#ifdef A7_LUT_MENU
#ifdef LB_WATCH
/* Keep the UI timer alive until a closing worker has actually been reaped. */
#define LUT_BOOT_ALIVE() ((!lut_boot_done&&!lp_closed(&s.power)) || (g_ws_pid && !g_lb_on))
#else
#define LUT_BOOT_ALIVE() (!lut_boot_done&&!lp_closed(&s.power))
#endif
#else
#define LUT_BOOT_ALIVE() 0
#endif
static struct a7_hud_context g_hud;
#ifdef A7_DOF_PROBE
#define DOF_ALIVE() (dof_phase!=0)   /* the director runs with the page closed: keep the resident timer scheduled */
#elif defined(A7_DOF_BRACKET)
#define DOF_ALIVE() (db_phase!=0||DB_ST_ALIVE())   /* 机内景深包围: 菜单关闭后继续 100 ms 节拍 */
#elif defined(A7_DOF_SWH)
#ifdef A7_TIMED_BULB
#ifdef A7_DOF_CAMNAME
#define DOF_ALIVE() (ds_phase!=0||fmem_on!=0||gate.state!=CG_IDLE||tb_rearm_pend!=0||tb_mf_rest_wait!=0||dof_menu_txn()!=0||g_hud.live!=0)
#else
#define DOF_ALIVE() (ds_phase!=0||fmem_on!=0||gate.state!=CG_IDLE||tb_rearm_pend!=0||tb_mf_rest_wait!=0||g_hud.live!=0)
#endif
#elif defined(A7_DOF_CAMNAME)
#define DOF_ALIVE() (ds_phase!=0||dof_menu_txn()!=0||g_hud.live!=0)
#else
#define DOF_ALIVE() (ds_phase!=0||g_hud.live!=0)
#endif
#else
#define DOF_ALIVE() 0
#endif
#ifdef A7_MWF_PROBE
#define MWF_ALIVE() 1   /* on-demand MWF probe: resident timer polls a flag; forks only when triggered */
#else
#define MWF_ALIVE() 0
#endif
/* ---- 自定义快门音菜单接线: 复用已绑定的 liba7r_capture_fresh_v12.so 事务通道 (s.audio / s.page) ---- */
static uint32_t aud_item(void){
 static uint32_t it=0xffffffffu;
 if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="自定义快门音";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
 return it;
}
static unsigned aud_display_val(void){   /* 最后确认值; 从未确认且无新鲜查询时未知(越界值绘制为「—」) */
 aud_sync(&g_aud_menu,&s.audio.report);
 return aud_cell(aud_display(&g_aud_menu));
}
static void aud_term_log(void){   /* 终态日志: 序号/状态/错误码 + 实际目标/门控/音频资源相位 */
 const struct mat_report*r=&s.audio.report;
 mp_trace_f("audt",r->request_seq,r->state,r->code);
 mp_trace_f("audg",r->target,r->gate,(r->capture.audio_phase<<8)|(r->capture.audio_result&0xffu));
}
static void aud_poll(void){   /* 常驻节拍: 按 request_seq 消费终态与新鲜查询, 刷新显示值; 忙时保留确认值 */
 uint32_t before=g_aud_menu.term_seq;
 aud_sync(&g_aud_menu,&s.audio.report);
 uint32_t ai=aud_item();if(ai<V7_ITEM_COUNT)a7_v7_value[ai]=(int16_t)aud_display_val();
 if(g_aud_menu.term_seq!=before){
  aud_msg_ticks=30u;aud_last_rc=s.audio.report.state==MAT_FAILED?s.audio.report.code:g_aud_menu.last_rc;
  aud_term_log();
  if(s.page.report.active&&s.v7.status)draw(0,s.v7_selected,0xffffffffu,0);
 }
}
static unsigned aud_menu_set(unsigned opt){
 uint32_t before=g_aud_menu.term_seq;
 int32_t d=aud_apply(&g_aud_menu,&s.audio,opt,&s.page.last_seq);   /* 候选只在终态 DONE 后生效; 失败保留确认值可原样重试 */
 uint32_t asset=opt<=AUD_OPT_MAX?aud_asset(opt):0xffffffffu;
 aud_last_rc=g_aud_menu.last_rc;aud_msg_ticks=30u;
 mp_trace_f("audw",opt,asset,g_aud_menu.last_rc);
 if(g_aud_menu.term_seq!=before)aud_term_log();
 if(!g_aud_menu.last_rc)(void)schedule();
 return aud_cell(d);
}
#ifdef A7_WIFI5G
/* ---- Wi-Fi 5GHz 提速 (纯 RAM Hook libNetService.so GOT, 零 Flash / 零原厂 Backup 写入) ---- */
#define W5G_OPT_PERSIST "/setting/a7r_wifi5g_opt"
static uint32_t w5g_item(void){
 static uint32_t it=0xffffffffu;
 if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="Wi-Fi 5GHz提速";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
 return it;
}
static int w5g_find_cb(void*i,unsigned sz,void*d){
 (void)sz;const struct{uint32_t addr;const char*name;}*p=i;
 if(!p||!p->name)return 0;
 /* 精确匹配库文件名（允许目录前缀），拒绝前缀相似名 */
 const char*a=p->name;const char*s=a;for(const char*q=a;*q;q++)if(*q=='/')s=q+1;
 static const char t[]="libNetService.so";unsigned k=0;while(t[k]&&s[k]&&s[k]==t[k])k++;
 if(!t[k]&&!s[k]){*(uintptr_t*)d=(uintptr_t)p->addr;return 1;}
 return 0;
}
static uintptr_t w5g_find_base(void){
 extern int dl_iterate_phdr(int(*)(void*,unsigned,void*),void*);
 uintptr_t base=0;dl_iterate_phdr(w5g_find_cb,&base);return base;
}
static int w5g_protect_rw(uintptr_t addr,uint32_t len){
 return tsc(125,(long)addr,(long)len,3)==0?0:-1;
}
static void*w5g_resolve_sym(const char*name){
 struct dinfo {const char*name;void*base;const char*symbol;void*address;};
 extern int dladdr(const void*,struct dinfo*);
 extern void*dlsym(void*,const char*);
 void*fn=dlsym(0,name);struct dinfo info={0};
 if(!fn||!dladdr((const void*)((uintptr_t)fn & ~(uintptr_t)1),&info))return 0;
 return w5g_backup_entry_ok(info.name,(uintptr_t)info.base,(uintptr_t)fn,name)?fn:0;
}
static const struct w5g_ops g_w5g_ops={w5g_find_base,w5g_protect_rw,w5g_resolve_sym,mp_trace_f,0};
static long w5gp_open(const char*p,int fl,int md){return tsc(5,(long)(uintptr_t)p,fl,md);}
static long w5gp_read(int fd,void*b,long l){return tsc(3,fd,(long)(uintptr_t)b,l);}
static long w5gp_write(int fd,const void*b,long l){return tsc(4,fd,(long)(uintptr_t)b,l);}
static long w5gp_fsync(int fd){(void)fd;return tsc(118,fd,0,0);}
static long w5gp_close(int fd){return tsc(6,fd,0,0);}
static long w5gp_rename(const char*f,const char*t){return tsc(38,(long)(uintptr_t)f,(long)(uintptr_t)t,0);}
static long w5gp_unlink(const char*p){return tsc(10,(long)(uintptr_t)p,0,0);}
static const struct w5gp_ops g_w5gp_ops={w5gp_open,w5gp_read,w5gp_write,w5gp_fsync,w5gp_close,w5gp_rename,w5gp_unlink};
static unsigned w5g_display_val(void){return g_w5g.installed?g_w5g.opt:W5G_OPT_AUTO;}
static unsigned w5g_menu_set(unsigned opt){
 if(opt>W5G_OPT_CH36)opt=W5G_OPT_AUTO;
 if(!w5g_boot_done){w5g_init(&g_w5g,&g_w5g_ops);w5g_boot_done=1u;}
 w5g_set_opt(&g_w5g,opt);
 if(opt!=w5g_saved){   /* 去重: 与上次成功保存值相同不写盘; 保存失败保留上次有效值, 下次再试 */
  int rc=w5gp_save(&g_w5gp_ops,W5G_OPT_PERSIST,opt);
  if(rc==W5GP_OK)w5g_saved=opt;
  mp_trace_f("w5sv",opt,(uint32_t)(rc==W5GP_OK),(uint32_t)rc);
 }
 mp_trace_f("w5mo",opt,g_w5g.status,g_w5g.installed);
 if(opt!=W5G_OPT_AUTO&&!g_w5g.installed)(void)schedule();
 return w5g_display_val();
}
static void w5g_boot_tick(void){
 if(!w5g_boot_done){
  w5g_init(&g_w5g,&g_w5g_ops);w5g_boot_done=1u;
  uint32_t b=0u;int lr=w5gp_load(&g_w5gp_ops,W5G_OPT_PERSIST,&b);   /* 缺失/损坏回退 AUTO, 不覆盖文件 */
  if(lr==W5GP_LD_OK){w5g_set_opt(&g_w5g,b);w5g_saved=b;uint32_t wi=w5g_item();if(wi<V7_ITEM_COUNT)a7_v7_value[wi]=(int16_t)w5g_display_val();}
  mp_trace_f("w5boot",b,(uint32_t)lr,g_w5g.status);
  return;
 }
 if(g_w5g.opt!=W5G_OPT_AUTO&&(++w5g_poll_div&7u)==0u){
  unsigned was=g_w5g.installed;
  /* 已安装也周期复核：库被替换/同址重载清槽时 w5g_revalidate 复位，再重装 */
  if(g_w5g.installed)(void)w5g_revalidate(&g_w5g);
  if(!g_w5g.installed&&g_w5g.status==W5G_ST_MISSING)(void)w5g_try_install(&g_w5g);
  if(g_w5g.installed!=was){uint32_t wi=w5g_item();if(wi<V7_ITEM_COUNT)a7_v7_value[wi]=(int16_t)w5g_display_val();}
 }
}
#define W5G_ALIVE() (!w5g_boot_done||(g_w5g.opt!=W5G_OPT_AUTO&&(g_w5g.installed||g_w5g.status==W5G_ST_MISSING)))
#else
#define W5G_ALIVE() 0
#endif
#ifdef A7_BULB14
/* ---- 长曝14位RAW（第 37 项）：用 /dev/mem 改 av-cam 的 96 字节窗口（社区公开补丁字节，见 bulb14.c）。
 * pread64/pwrite64(180/181) 走内核线性映射；r3 是 64 位偏移的对齐空位，r4:r5 放 PA。 ---- */
static uint32_t b14_item(void){
 static uint32_t it=0xffffffffu;
 if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="长曝14位RAW";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
 return it;
}
static long g_b14_fd=-1;
static int b14_open(void){if(g_b14_fd<0)g_b14_fd=tsc(5,(long)(uintptr_t)"/dev/mem",0x2,0);return g_b14_fd>=0?0:-1;}
static void b14_close(void){if(g_b14_fd>=0){tsc(6,g_b14_fd,0,0);g_b14_fd=-1;}}
static int b14_rd(void*w,uint32_t n,uint32_t pa){long r=tsc6(180,g_b14_fd,(long)(uintptr_t)w,(long)n,0,(long)pa,0);return r==(long)n?0:-1;}
static int b14_wr(const void*w,uint32_t n,uint32_t pa){long r=tsc6(181,g_b14_fd,(long)(uintptr_t)w,(long)n,0,(long)pa,0);return r==(long)n?0:-1;}
static const struct b14_ops g_b14_ops={b14_open,b14_close,b14_rd,b14_wr};
static unsigned b14_display(int st){
 return st==0||st==1?(unsigned)st:2u; /* ocount => unknown */
}
static unsigned b14_menu_set(unsigned opt){
 int rc=b14_set(&g_b14_ops,(int)opt);
 int st=b14_state(&g_b14_ops);
 mp_trace_f("b14s",opt,(uint32_t)rc,(uint32_t)st);
 return b14_display(st);
}
static void b14_refresh(void){
 uint32_t it=b14_item();
 if(it>=V7_ITEM_COUNT)return;
 int st=b14_state(&g_b14_ops);
 a7_v7_value[it]=(int16_t)b14_display(st);
 mp_trace_f("b14b",(uint32_t)st,it,a7_v7_value[it]);
}
static void b14_boot_tick(void){
 static unsigned done;
 if(done)return;done=1u;
 b14_refresh();
#ifdef A7_BULB14_SELFTEST
 uint32_t it=b14_item();
 if(it>=V7_ITEM_COUNT||a7_v7_value[it]!=0)return;
 v7_write_opt(it,0xffffffffu,1);
 mp_trace_f("b14t1",it,a7_v7_value[it],b14_state(&g_b14_ops));
 v7_write_opt(it,0xffffffffu,0);
 mp_trace_f("b14t2",it,a7_v7_value[it],b14_state(&g_b14_ops));
 b14_refresh();
#endif
}
#endif
#ifdef A7_DOF_CAMNAME
static uint32_t nm_item(void){
 static uint32_t it=0xffffffffu;
 if(it>=0xfffffffeu){it=0xfffffffeu;for(unsigned i=0;i<V7_ITEM_COUNT;i++){if(v7_items[i].kind!=2)continue;const char*z=v7_items[i].z,*t="景深命名";while(*t&&*z==*t){z++;t++;}if(!*t&&!*z){it=i;break;}}}
 return it;
}
static unsigned nm_menu_set(unsigned opt){
 if(opt>2u)opt=0;
 if(!opt){dof_menu_set_mode(DM_MODE_OFF);return 0;}
 if(!dof_cam_ready()){mp_trace_f("dnerr",7u,opt,0);return 0;}
 if(dof_menu_txn()){
  uint32_t cap=0;dof_menu_progress(0,0,&cap);
  if(cap)return 0;
  dof_menu_clear();
  if(dof_menu_txn())return 0;
 }
 dof_menu_set_mode(opt);
 unsigned m=dof_menu_mode();
 mp_trace_f("dnmode",opt,m,(uint32_t)(uintptr_t)dof_cam_source());
 return m;
}
#endif
#ifdef A7_V82_PROBE
/* 诊断构建专用（A7_V82_PROBE，不进产品构建）：开机读/改存储卡相关原厂设置，验证"优先卡槽"等对照。 */
static void v82_probe_tick(void){
 static unsigned done;
 if(done)return;done=1u;
 int ok=pm_ready();
 mp_trace_f("cprobe",(uint32_t)ok,0,0);
 static const int procs[]={197,199,85,84,55,196};
 for(unsigned i=0;i<sizeof procs/sizeof procs[0];i++){int v=-1;int r=pm_get(procs[i],&v);mp_trace_f("cpr",(uint32_t)procs[i],(uint32_t)r,(uint32_t)v);}
#ifdef A7_V82_PROBE_SLOT
 {int v=-1;if(pm_get(197,&v)&&v!=A7_V82_PROBE_SLOT){pm_set(197,A7_V82_PROBE_SLOT);int w=-1;pm_get(197,&w);mp_trace_f("cpset",(uint32_t)v,(uint32_t)w,0);}}
#endif
}
#endif
/* ---- editable quick page (touch only, no key is taken over): a long press on a quick cell asks which item goes into it (the list pages are the picker),
 * a long press on a list row asks which cell it replaces, a long press on the first tab twice restores the default table. The table is saved in a
 * small file after every change and read when the page opens (quick_edit.c: stable item ids, checksum; a damaged or unknown file means the default). ---- */
#define QE_FILE "/tmp/a7r_quick.bin"
#define QE_LONG_TICKS 7u   /* 100 ms ticks a finger has to stay down: about 0.7 s */
static char qe_buf[64];
static void qe_load(void){
 uint8_t b[QE_BYTES+4];long fd=tsc(5,(long)(uintptr_t)QE_FILE,0,0);   /* O_RDONLY */
 if(fd<0){mp_trace_f("qld",0,0,0);return;}
 long n=tsc(3,fd,(long)(uintptr_t)b,sizeof b);tsc(6,fd,0,0);
 int ok=n==(long)QE_BYTES&&qe_decode(b,(unsigned)n);mp_trace_f("qld",(uint32_t)ok,(uint32_t)n,0);
}
static void qe_save(void){
 uint8_t b[QE_BYTES];unsigned n=qe_encode(b);
 long fd=tsc(5,(long)(uintptr_t)QE_FILE,0x241,0644);   /* O_WRONLY|O_CREAT|O_TRUNC; shortcut: a torn write fails the checksum and falls back to the default */
 if(fd<0){mp_trace_f("qsv",0,0,0);return;}
 long w=tsc(4,fd,(long)(uintptr_t)b,n);tsc(118,fd,0,0);tsc(6,fd,0,0);mp_trace_f("qsv",w==(long)n,(uint32_t)w,0);
}
static void qe_texts(void){   /* prompts of the pick modes: hint row (and, on the quick page, the strip), read by the page renderer */
 a7_hint_text=0;a7_strip_text=0;a7_qe_mode=(uint8_t)s.qe_mode;pick_sync();
 if(s.qe_mode==1u)a7_hint_text="点选要放入快捷页的项目，点「取消」退出";
 else if(s.qe_mode==2u){a7_hint_text=qe_buf;a7_strip_text="放入哪一格？";}
 else if(s.qe_reset_arm&&a7_rail==0u)a7_hint_text="再长按「快捷」页签，确认恢复默认";
#ifdef A7_LUT_BLIND
 if(g_lb_on&&!a7_hint_text)a7_hint_text=lut_blind_label(&g_lb);   /* the blind-write test says which step is running */
#endif
#ifdef A7_LUT_MENU
 if(lut_save_error&&!a7_hint_text){lut_save_error--;a7_hint_text="LUT 保存失败";}
#ifdef LB_WATCH
 if(!g_lb_on&&g_ws_neutral_error&&!a7_hint_text){g_ws_neutral_error--;a7_hint_text="LUT 恢复失败";}
 if(g_lb_on && g_ws_failures>=2 && !a7_hint_text)a7_hint_text="LUT 启动失败";
#endif
 if(g_lut_msg_ticks&&!a7_hint_text){g_lut_msg_ticks--;a7_hint_text="自定义：先连电脑导入 LUT";}
	 if(g_lut_opt==LUT_OPT_CUSTOM&&!a7_hint_text){lb_menu_load_name(g_lut_slot);
	  if(g_lut_name[0]){static char hb[64];unsigned k=0;const char*p=g_lut_slot?"槽2 ":"槽1 ";while(*p&&k<60)hb[k++]=*p++;for(unsigned j=0;g_lut_name[j]&&k<60;j++)hb[k++]=g_lut_name[j];hb[k]=0;a7_hint_text=hb;}
	  else a7_hint_text=g_lut_slot?"自定义槽 2":"自定义槽 1";}
#endif
#ifdef A7_TIMED_BULB
 if(tb_msg_ticks&&tb_msg_text&&!a7_hint_text)a7_hint_text=tb_msg_text;
#endif
 if(aud_msg_ticks&&!a7_hint_text){
  a7_hint_text=aud_last_rc==0?(g_aud_menu.pending_seq?"快门音：切换中...":"快门音：已切换完成"):
               aud_last_rc==MAT_BUSY?"快门音：切换中请稍候":
               aud_last_rc==MAT_TIMEOUT?"快门音：切换超时，已保留原设置":"快门音：音频后端未就绪";
 }
#ifdef A7_WIFI5G
 if(!a7_hint_text&&cur_item()==w5g_item()){
  if(g_w5g.opt!=W5G_OPT_AUTO){
   if(g_w5g.installed){   /* 已挂钩≠已保存: 保存失败时提示设置未写盘 */
    if(w5g_saved!=g_w5g.opt)a7_hint_text=g_w5g.opt==W5G_OPT_CH149?"5GHz：已挂钩 CH149，设置未保存":"5GHz：已挂钩 CH36，设置未保存";
    else a7_hint_text=g_w5g.opt==W5G_OPT_CH149?"5GHz：已挂钩 CH149":"5GHz：已挂钩 CH36";
   }
   else if(g_w5g.status==W5G_ST_BAD_SIG)a7_hint_text="5GHz：库指纹不匹配已停用";
   else if(g_w5g.status==W5G_ST_BAD_PROT)a7_hint_text="5GHz：内存权限修改失败";
   else if(g_w5g.status==W5G_ST_BAD_ORIG)a7_hint_text="5GHz：原厂函数未解析，保持自动";
   else if(g_w5g.status==W5G_ST_WRITE_FAIL)a7_hint_text="5GHz：挂钩校验失败已回退";
   else a7_hint_text="5GHz：等待 Wi-Fi 模块加载";
  }
 }
#endif
 if(!a7_hint_text&&a7_pick.on){
  static char pkh[64];unsigned po=0;
#ifdef A7_DOF_SWH
  if(a7_pick.item==ds_item()){
   const char*sn="标准(4)";
   if(ds_step_opt==0u)sn="精细(2)";
   else if(ds_step_opt==2u)sn="大幅(5)";
   const char*a="当前步幅：",*b=" · 点选开始，MENU 返回";
   while(*a&&po<60)pkh[po++]=*a++;while(*sn&&po<60)pkh[po++]=*sn++;while(*b&&po<60)pkh[po++]=*b++;
   pkh[po]=0;a7_hint_text=pkh;
  }
#endif
#ifdef A7_TIMED_BULB
  if(!a7_hint_text&&a7_pick.item==tb_item()){
   unsigned cs=tb_custom();
   const char*a="单张 · 自定义 ";
   if(tb_cont_mode==1u)a="连续 · 自定义 ";
   else if(tb_cont_mode==2u)a="星轨间隔 · 自定义 ";
   else if(tb_cont_mode==3u)a="HDR3张(T/4·T·4T) · 自定义 ";
   while(*a&&po<54)pkh[po++]=*a++;
   char d[8];unsigned dn=0,v=cs;do{d[dn++]=(char)('0'+v%10u);v/=10u;}while(v&&dn<8);
   while(dn&&po<58)pkh[po++]=d[--dn];
   const char*b="s";while(*b&&po<62)pkh[po++]=*b++;
   pkh[po]=0;a7_hint_text=pkh;
  }
#endif
#ifdef A7_DOF_SWH
  if(!a7_hint_text&&a7_pick.item==fmem_item()){
   const char*a="已存：A=";while(*a&&po<40)pkh[po++]=*a++;
   if(fmem_dist[0]>=0){char d[8];unsigned dn=0,v=(unsigned)fmem_dist[0];do{d[dn++]=(char)('0'+v%10u);v/=10u;}while(v&&dn<8);while(dn&&po<48)pkh[po++]=d[--dn];}
   else{const char*u="未记";while(*u&&po<48)pkh[po++]=*u++;}
   const char*m=" · B=";while(*m&&po<54)pkh[po++]=*m++;
   if(fmem_dist[1]>=0){char d[8];unsigned dn=0,v=(unsigned)fmem_dist[1];do{d[dn++]=(char)('0'+v%10u);v/=10u;}while(v&&dn<8);while(dn&&po<62)pkh[po++]=d[--dn];}
   else{const char*u="未记";while(*u&&po<62)pkh[po++]=*u++;}
   pkh[po]=0;a7_hint_text=pkh;
  }
#endif
 }
 if(!a7_hint_text&&a7_rail==0u&&!a7_pick.on&&v7_quick_guided)a7_hint_text="点顶栏/前拨轮切页 · 长按卡片自定义";
}
static void qe_item_prompt(uint32_t item){   /* qe_buf = 点一格放入「name」 (name is at most 40 bytes, the whole text stays under 63) */
 const char*a="点一格放入「",*z=v7_items[item].z,*e="」";unsigned o=0;
 for(;*a;a++)qe_buf[o++]=*a;for(;*z&&o<58u;z++)qe_buf[o++]=*z;for(;*e;e++)qe_buf[o++]=*e;qe_buf[o]=0;
}
static void qe_enter_cell_pick(uint32_t item){   /* mode 2: which cell does this item replace? (the quick page is the picker) */
 if(item>=V7_ITEM_COUNT)return;
 s.qe_mode=2u;s.qe_item=item;s.qe_reset_arm=0;qe_item_prompt(item);
 v7_rail_set(0);mp_trace_f("qpick",2,item,0);
}
static void qe_enter_item_pick(unsigned cell){   /* mode 1: which item goes into this cell? (the list pages are the picker) */
 s.qe_mode=1u;s.qe_cell=cell;s.qe_reset_arm=0;
 v7_rail_set(1);mp_trace_f("qpick",1,cell,0);
}
static void qe_finish(unsigned cell,uint32_t item){
 qe_place(cell,item);qe_save();s.qe_mode=0;
 v7_rail_set(0);v7_select(cell);mp_trace_f("qedit",cell,item,0);
}
static void qe_cancel(void){s.qe_mode=0;v7_rail_set(0);mp_trace_f("qcan",0,0,0);}
static void qe_pick_here(void){   /* OK or a release on a card / row while a pick is on */
 if(s.qe_mode==1u){uint32_t i=cur_item();if(a7_rail>=1u&&a7_rail<=V7_CAT_COUNT&&i!=0xffffffffu)qe_finish(s.qe_cell,i);}
 else if(s.qe_mode==2u){if(a7_rail==0u&&s.v7_selected<V7_QUICK_COUNT)qe_finish(s.v7_selected,s.qe_item);}
}
static void qe_reset_press(void){   /* long press on the first tab: the first one arms (prompt in the hint row), a second one within about 8 s restores the default table */
 if(s.qe_reset_arm){qe_defaults();qe_save();s.qe_reset_arm=0;v7_load_visible();draw(0,s.v7_selected,0xffffffffu,0);mp_trace_f("qrst",0,0,0);}
 else{s.qe_reset_arm=80u;draw(0,s.v7_selected,0xffffffffu,0);}
}
static void v7_ok(void){   /* OK or a second touch: an action row (no options) and the stock-menu tab open the stock menu, everything else adjusts */
 if(s.qe_mode){qe_pick_here();return;}
 if(a7_pick.on)return;
 uint32_t idx=cur_item();
 if(a7_rail==6u||(idx!=0xffffffffu&&!v7_items[idx].ocount&&v7_items[idx].kind==0)){if(a7_rail!=6u&&v7_open_page(idx))return;v7_open_stock();return;}
 if(idx!=0xffffffffu&&v7_items[idx].ocount>3u){pick_open(idx);return;}   /* more than 3 options: pick from a list instead of cycling */
 v7_adjust_dir(1);
}
/* InfraTp (A7R III FW 3.10; offsets from the old ct-input-watch observer, layout confirmed by the SetTpEventSw / SetTpRawEvent disassembly):
 * slot libObj+0x12d4ebc -> object whose vtable is libObj+0x1205820; byte +0x20 suppression, +0x32 event switch, +0x35 raw events. */
static uint32_t tp_obj(void){if(!s.lo_base)return 0;uint32_t tp=*(volatile uint32_t*)(uintptr_t)(s.lo_base+0x12d4ebcu);
 if(tp<0x1000u||*(volatile uint32_t*)(uintptr_t)tp!=s.lo_base+0x1205820u)return 0;return tp;}
static uint32_t tp_flags(void){uint32_t tp=tp_obj();if(!tp)return 0xffffffffu;
 return (uint32_t)*(volatile uint8_t*)(uintptr_t)(tp+0x20)|((uint32_t)*(volatile uint8_t*)(uintptr_t)(tp+0x32)<<8)|((uint32_t)*(volatile uint8_t*)(uintptr_t)(tp+0x35)<<16);}
static void tp_event_sw(int on){extern void*dlsym(void*,const char*);void*fn=dlsym(0,"_ZN12InputService12setTpEventSwEb");if(fn)((int(*)(int))(uintptr_t)fn)(on);}
static uint32_t touch_hit(int32_t x,int32_t y){
 if(stock_page_up())return 0;   /* framebuffer point -> (kind<<8)|index: 1 card or row, 2 tab, 3 group strip segment; 0 nothing (geometry: graphics.h A7_*) */
 if(x>640||y>480){x/=2;y/=2;}
 if(y>=0&&y<A7_TAB_H&&x>=A7_TAB_X0&&x<A7_TAB_X0+A7_TAB_W*7)return 0x200u|(uint32_t)((x-A7_TAB_X0)/A7_TAB_W);
 if(x>=A7_QUICK_X0&&x<A7_QUICK_X0+A7_QUICK_PITCH_X*A7_QUICK_COLS){
  if(a7_rail==0&&!a7_pick.on){if(y>=A7_ROW0&&y<A7_ROW0+A7_QUICK_PITCH_Y*3){unsigned col=(unsigned)((x-A7_QUICK_X0)/A7_QUICK_PITCH_X),row=(unsigned)((y-A7_ROW0)/A7_QUICK_PITCH_Y),q=row*A7_QUICK_COLS+col;if(q<V7_QUICK_COUNT)return 0x100u|q;}}
  else{if(y>=A7_ROW0&&y<A7_ROW0+A7_LIST_PITCH*A7_LIST_ROWS){unsigned r=(unsigned)((y-A7_ROW0)/A7_LIST_PITCH);if(r<list_rows())return 0x100u|r;}
       if(y>=A7_STRIP_Y-4&&y<A7_STRIP_Y+A7_STRIP_H+4)return 0x300u|(uint32_t)((x-A7_STRIP_X)/A7_STRIP_W);}
 }
 return 0;
}
static void v7_touch_down(int32_t x,int32_t y){   /* finger down: tabs and the group strip act at once, a cell or row is highlighted at once, the hold timer of a long press starts */
 uint32_t h=touch_hit(x,y);
 int again=s.hook_down_ok&&!s.lp_fired&&h&&h==s.hook_down_q;   /* another frame of the press that is already on: keep its timer and selection state */
 s.hook_down_x=(uint32_t)x;s.hook_down_y=(uint32_t)y;s.hook_down_ok=1;
 if(!again){s.hook_down_q=h;s.hook_down_sel=0;s.lp_ticks=0;s.lp_fired=0;}
 if((h>>8)==2u){if(s.qe_mode&&(h&0xffu)==0u)qe_cancel();else if(s.qe_mode&&(h&0xffu)==6u){/* 换格模式屏蔽误触原厂页签 */}else if(a7_pick.on&&(h&0xffu)==a7_rail)pick_cancel();else v7_rail_set(h&0xffu);}
 else if((h>>8)==3u){unsigned seg=h&0xffu;if(a7_pick.on){if(seg==0u)pick_page(-1);else if(seg==2u)pick_page(1);}else if(seg==0u)v7_group_step(-1);else if(seg==2u)v7_group_step(1);}
 else if((h>>8)==1u){unsigned q=h&0xffu;if(a7_pick.on){if(!again)v7_select(q);}   /* option list: the row is highlighted at once, the release chooses it (s.v7_selected is the page below and says nothing here) */
  else{if(!again)s.hook_down_sel=(s.v7_selected==q);if(!s.hook_down_sel)v7_select(q);}}
}
static void v7_touch_up(int32_t x,int32_t y){   /* finger up: a release on the card / row that was touched picks (pick mode) or, when it was already highlighted, adjusts; a long press has done its work already */
 int32_t hx=x,hy=y;
 if(s.hook_down_ok&&(hx<=0||hy<=0)){hx=(int32_t)s.hook_down_x;hy=(int32_t)s.hook_down_y;}
 int was=s.hook_down_ok;s.hook_down_ok=0;
 uint32_t h=touch_hit(hx,hy);
 if((h>>8)==1u&&h==s.hook_down_q&&!s.lp_fired){if(a7_pick.on){if(was)pick_choose();}else if(s.qe_mode)qe_pick_here();else if(s.hook_down_sel)v7_ok();}
 mp_trace("tap",h,s.hook_down_sel,s.hook_down_q);
}
static void v7_press_tick(void){   /* every 100 ms: toast timers & default-reset arming time out; a finger held on a card, row or the first tab becomes a long press */
 int redraw=0;
 if(s.qe_reset_arm&&--s.qe_reset_arm==0u)redraw=1;
#ifdef A7_TIMED_BULB
 if(tb_msg_ticks&&--tb_msg_ticks==0u)redraw=1;
#endif
 if(aud_msg_ticks&&--aud_msg_ticks==0u)redraw=1;
 if(redraw)draw(0,s.v7_selected,0xffffffffu,0);
 if(!s.hook_down_ok||s.lp_fired||a7_pick.on||++s.lp_ticks<QE_LONG_TICKS)return;
 s.lp_fired=1;
 uint32_t h=s.hook_down_q;unsigned kind=h>>8,i=h&0xffu;
 mp_trace_f("lp",h,a7_rail,s.qe_mode);
 if(s.qe_mode)return;
 if(kind==1u){
  if(a7_rail==0u){if(i<V7_QUICK_COUNT)qe_enter_item_pick(i);}
  else if(a7_rail<=V7_CAT_COUNT){const struct v7_group*g=cur_group();if(g&&i<list_rows())qe_enter_cell_pick(g->ifirst+a7_top+i);}
 }else if(kind==2u&&i==0u&&a7_rail==0u)qe_reset_press();
}
/* The stock keeps the touch digitizer's event switch off in menus (and turns it off again on view entry and on finder/LCD changes), so no touch
 * frame reaches the page. While the page is up on the LCD keep it on; the frames then arrive in input_hook (press -> highlight, release -> adjust). */
static unsigned g_kr_key,g_kr_ticks;   /* 方向键/摇杆长按连发：按住 400ms 后每 100ms 自动连跳 */
static void v7_nav_dir(unsigned k){
 if(a7_pick.on){pick_key(k,2u);return;}
 if(a7_rail==0){
  uint32_t sel=s.v7_selected<V7_QUICK_COUNT?s.v7_selected:0u,col=sel%A7_QUICK_COLS,row=sel/A7_QUICK_COLS;
  if(k==1u)row=(row+2u)%3u;else if(k==2u)row=(row+1u)%3u;else if(k==5u)col=(col+1u)%A7_QUICK_COLS;else col=(col+A7_QUICK_COLS-1u)%A7_QUICK_COLS;
  v7_select(row*A7_QUICK_COLS+col);
 }else{
  if(k==1u)v7_move(-1);else if(k==2u)v7_move(1);
  else if(k==5u)v7_group_step(1);else if(k==6u)v7_group_step(-1);
 }
}
static void v7_key_repeat_tick(void){
 if(!g_kr_key)return;
 if(lp_closed(&s.power)||!s.page.report.active||!s.v7.status||!s.r.view_live||s.qe_mode||stock_page_up()){g_kr_key=0;g_kr_ticks=0;return;}
 if(++g_kr_ticks>=4u)v7_nav_dir(g_kr_key);
}
static void touch_poll(void){
 v7_key_repeat_tick();
 extern void*dlsym(void*,const char*);
 if(!s.ms_ready){s.ms_ready=1;
  s.ms_pos_fn=(uint32_t)(uintptr_t)dlsym(0,"_ZNK2ux6wgtsys12WidgetSystem24getMousePosInFramebufferEhRsS2_");
  if(s.ms_pos_fn&&*(volatile uint32_t*)(uintptr_t)(s.ms_pos_fn-0x5ccba1u)==0x464c457fu)s.lo_base=s.ms_pos_fn-0x5ccba1u;   /* libObj base = symbol - its link address */
  mp_trace_f("msres",s.ms_pos_fn,0,s.lo_base);}
 if(!s.lo_base||!s.v7.status||!s.page.report.active)return;
 uint32_t f=tp_flags();
 if(!s.ms_have){s.ms_have=1;s.tp_last=f;mp_trace_f("tpf0",f,tp_obj(),s.lo_base);}
 if(f!=s.tp_last){s.tp_last=f;mp_trace("tpf",f,s.evf_active,0);}
 pm_verify_tick();v7_live_tick();v7_press_tick();
#ifdef A7_LUT_PROBE
 if(g_lp_on)lut_probe_tick(&g_lp);
#endif
#ifdef A7_LUT_BLIND
 if(g_lb_on){LBDB(9,g_lb.step,g_lb.wait);lut_blind_tick(&g_lb);}
#endif

 if(f!=0xffffffffu&&!((f>>8)&0xffu)&&!s.evf_active){tp_event_sw(1);s.tp_forced=1;mp_trace("tpon",s.evf_active,tp_flags(),0);}
}
int mp_v7_key(uint32_t e){   /* v7 page input. Ids as noted on the camera (press = base+2, release = base+1 for buttons):
 * arrows 0x15010070 up / 80 down / 90 right / a0 left, OK 0x15010060, multi-selector press 0x15010460 and 0x150104b0 left / c0 right / d0 down / e0 up,
 * MENU 0x15010110 (left to the framework), control wheel 0x150701da cw / db ccw, rear dial 0x1507003a cw / 3b ccw, front dial 0x1507004b cw / 4a ccw,
 * finder 0x15070192 / LCD 0x15070191. Front dial switches the page; quick grid: arrows move, lists: up/down rows, left/right groups, OK or rear dial adjust */
 unsigned st=e&15u,k=0;
 switch(e){
  case 0x150701dau:k=10;break;case 0x150701dbu:k=11;break;case 0x1507003au:k=12;break;case 0x1507003bu:k=13;break;case 0x1507004bu:k=14;break;case 0x1507004au:k=15;break;
  case 0x15070192u:s.evf_active=1;mp_trace_f("evf",1,0,0);return 1;
  case 0x15070191u:s.evf_active=0;mp_trace_f("evf",0,0,0);return 1;
  default:break;}
 if(!k){
  switch(e&~15u){case 0x15010070u:case 0x150104e0u:k=1;break;case 0x15010080u:case 0x150104d0u:k=2;break;case 0x15010060u:case 0x15010460u:k=3;break;case 0x15010110u:k=4;break;
   case 0x15010090u:case 0x150104c0u:k=5;break;case 0x150100a0u:case 0x150104b0u:k=6;break;default:return 0;}
  if(st!=1u&&st!=2u&&st!=4u)return 0;
 }
 mp_trace("key",e,k,s.page.report.active);
 if(lp_closed(&s.power)||!s.page.report.active||!s.v7.status){g_kr_key=0;g_kr_ticks=0;return 1;}
 if(k==1u||k==2u||k==5u||k==6u){
  if(st==2u){g_kr_key=k;g_kr_ticks=0;}
  else if(st==1u&&g_kr_key==k){g_kr_key=0;g_kr_ticks=0;}
 }else if(st==2u){g_kr_key=0;g_kr_ticks=0;}
 if(s.qe_mode&&k==4u){if(st==2u)qe_cancel();return 1;}   /* MENU leaves a pick instead of the menu */
 if(a7_pick.on&&k<14u){pick_key(k,st);return 1;}   /* the option list takes dials, arrows, OK and MENU; the front dial still switches page (and closes it) */
 if(k==14u){v7_rail_set((a7_rail+6u)%7u);return 1;}   /* front dial CW = left (reversed per user) */
 if(k==15u){v7_rail_set((a7_rail+1u)%7u);return 1;}   /* front dial CCW = right */
 if(a7_rail==0){
  uint32_t sel=s.v7_selected<V7_QUICK_COUNT?s.v7_selected:0u,col=sel%A7_QUICK_COLS,row=sel/A7_QUICK_COLS;
  if(k==10u)v7_select((sel+1u)%V7_QUICK_COUNT);else if(k==11u)v7_select((sel+V7_QUICK_COUNT-1u)%V7_QUICK_COUNT);
  else if(k==12u)v7_adjust_dir(1);else if(k==13u)v7_adjust_dir(-1);
  else if(st==2u&&k==3u)v7_ok();
  else if(st==2u&&k!=4u&&k<10u){
   if(k==1u)row=(row+2u)%3u;else if(k==2u)row=(row+1u)%3u;else if(k==5u)col=(col+1u)%A7_QUICK_COLS;else col=(col+A7_QUICK_COLS-1u)%A7_QUICK_COLS;
   v7_select(row*A7_QUICK_COLS+col);
  }else if(st==2u&&k==4u){s1_exit();}   /* MENU: leave menu mode like a half-press does (a plain view close is undone by the camera) */
 }else{
  if(k==10u)v7_move(1);else if(k==11u)v7_move(-1);
  else if(k==12u)v7_adjust_dir(1);else if(k==13u)v7_adjust_dir(-1);
  else if(st==2u&&k==3u)v7_ok();
  else if(st==2u&&k==1u)v7_move(-1);else if(st==2u&&k==2u)v7_move(1);
  else if(st==2u&&k==5u)v7_group_step(1);else if(st==2u&&k==6u)v7_group_step(-1);
  else if(st==2u&&k==4u){s1_exit();}
 }
 return 1;
}
static int hijack_stock_menu(int apply){
 struct a7_menu_snapshot q;
 if(a7_menu_take_snapshot(s.a.reader,s.a.reader_context,s.a.view_manager_global,s.a.view_registry_singleton,0xaa,&q)){s.page.report.draws=0;s.page.report.event_count++;return 0;}
 s.page.report.exits=q.selected_count;s.page.report.ticks=q.registry_count;if(q.selected_count!=1||!q.selected_node){s.page.report.draws=0;return 0;}
 uint32_t*n=(uint32_t*)(uintptr_t)q.selected_node;
 int ours=eq(q.selected_module,MP_CORE_PATH);
 if(!ours&&!s.stock_orig_mod){s.stock_orig_mod=n[4];s.stock_orig_fac=n[5];mp_trace_f("sorg",n[4],n[5],0);}   /* the stock entry of view 0xAA, kept so the stock menu can be handed back */
 if(apply==2){if(!ours||!s.stock_orig_mod)return 0;n[4]=s.stock_orig_mod;n[5]=s.stock_orig_fac;s.page.report.requests++;return 1;}   /* 2: give view 0xAA back to the stock factory */
 if(ours){s.page.report.draws=1;return 1;}
 s.page.report.draws=2;
 if(!apply)return 1;
 if(s.stock_gate_until){if(now_s()<s.stock_gate_until)return 1;s.stock_gate_until=0;}   /* the stock menu owns view 0xAA until the gate is over */
 n[4]=(uint32_t)(uintptr_t)MP_CORE_PATH;n[5]=(uint32_t)(uintptr_t)MP_FACTORY_NAME;
 s.page.report.requests++;
 return 1;
}
static int push_key(uint32_t id){
 void*ev=s.a.navigation.allocate(16);
 if(!ev){s.page.report.error=120;return 0;}
 for(unsigned i=0;i<16;i++)((uint8_t*)ev)[i]=0;
 s.a.event_ctor(ev,id,s.key_meta?(unsigned char)s.key_dest:4,s.key_meta?(unsigned char)s.key_cat:1);   /* same dest/category as the real key events we have seen */
 int rc=s.a.navigation.push(s.a.navigation.event_manager,ev,1);
 s.page.report.error=100u+(uint32_t)rc;
 if(rc)s.a.navigation.release(ev);
 return !rc;
}
static void s1_exit(void){   /* closing view 0xAA is undone by the camera (still in menu mode, it opens the view again 0.17 s later); a half-press leaves menu mode for good, so send that key */
 uint32_t e=s.page.report.error;int a=push_key(0x15010022u),b=push_key(0x15010021u);s.page.report.error=e;mp_trace_f("s1x",(uint32_t)a,(uint32_t)b,(s.key_meta<<16)|(s.key_dest<<8)|s.key_cat);
}
void mp_key_meta(uint32_t id,uint32_t d,uint32_t c){if((id>>24)==0x15u){s.key_meta=1;s.key_dest=d;s.key_cat=c;mp_trace("evm",id,d,c);}}
static int probe_stock_open(void){
 if(s.probe_done)return 1;s.probe_done=1;
 hijack_stock_menu(1);
 a7_navigation_target(&s.a.navigation,0,0xaa,19,&s.probe_nav);
 s.stock.attempted=1;s.stock.returned=s.probe_nav.status;s.stock.exception=s.probe_nav.caught_exception;
 s.key_probe=push_key(0x15010080u);
 return s.probe_nav.submitted;
}
/* ---- P2-10: 拍摄期迷你 HUD（菜单关闭时显示景深进度或定时B门倒计时，进菜单/休眠/空闲立即销毁） ---- */
static void hud_hide(void){if(g_hud.live)a7_hud_hide_caught(&g_hud);}
static void hud_put_str(char*b,unsigned*o,const char*t){while(*t&&*o<60u)b[(*o)++]=*t++;}
static void hud_put_u(char*b,unsigned*o,unsigned v){char d[10];unsigned n=0;do{d[n++]=(char)('0'+v%10u);v/=10u;}while(v&&n<10u);while(n&&*o<60u)b[(*o)++]=d[--n];}
static void hud_put_mmss(char*b,unsigned*o,unsigned sec){
 unsigned m=sec/60u,sc=sec%60u;
 if(*o<56u){b[(*o)++]=(char)('0'+(m/10u)%10u);b[(*o)++]=(char)('0'+m%10u);b[(*o)++]=':';b[(*o)++]=(char)('0'+sc/10u);b[(*o)++]=(char)('0'+sc%10u);}
}
static void hud_sync(void){
 if(s.r.view_live||s.v7.status||lp_closed(&s.power)||__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)){hud_hide();return;}
 char buf[64];unsigned o=0;buf[0]=0;
 /* 待命期 (ds_phase==7 / CG_ARMED) 不弹出 HUD，100% 保留原厂取景 OSD 供对焦构图；
  * 仅在自动步进连拍或 B 门黑屏曝光/收尾期间显示轻量进度条，结束后立即销毁还回原厂 OSD。 */
#ifdef A7_DOF_SWH
 if(ds_phase>=2u&&ds_phase!=7u){
  unsigned done=ds_total>=ds_rem?(ds_total-ds_rem):0u;
  hud_put_str(buf,&o,"景深合成 ");hud_put_u(buf,&o,done);hud_put_str(buf,&o,"/");hud_put_u(buf,&o,ds_total);hud_put_str(buf,&o," · MENU中止");
 }
#endif
#ifdef A7_TIMED_BULB
 if(!o&&gate.state==CG_EXPOSING){
  uint32_t now=tb_now_ms();
  uint32_t el_ms=(uint32_t)(now-gate.started);
  if(el_ms>=400u){   /* 避开 B 门起拍瞬间相机切换黑屏层，确保 HUD 稳稳浮在黑屏顶层 */
   unsigned el=el_ms/1000u,tot=gate.duration/1000u;
   if(el>tot)el=tot;
   hud_put_str(buf,&o,"B门曝光 ");hud_put_mmss(buf,&o,el);hud_put_str(buf,&o," / ");hud_put_mmss(buf,&o,tot);
  }
 }else if(!o&&gate.state==CG_RELEASING){
  hud_put_str(buf,&o,"B门收尾保存中...");
 }
#endif
 buf[o]=0;
 if(!o){hud_hide();return;}
 if(!s.a.refresh())return;
 a7_hud_show_caught(&g_hud,&s.a.graphics,s.r.owner,buf);
}

static void*factory_inner(uint32_t id,void*manager,uintptr_t lr){
 if(!s.initialized||tid(0)!=s.r.owner||syscall0(20)!=s.r.pid)return 0;s.r.factory_calls++;s.r.factory_lr=(uint32_t)lr;
 hud_hide();   /* 打开菜单前先彻底销毁拍摄期迷你 HUD，避免图层并存 */
 {uint32_t why=1;if(!s.admission||s.r.phase!=MP_RESIDENT||s.r.view_live||s.gfx.report.uncertain||__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)){why=1;}else if(id!=0xffc&&id!=0xaa){why=2;}else if((uintptr_t)manager!=s.vm){why=3;}else if(!s.a.refresh()){why=4;}else if(!take()){why=5;}else if(!registry_ours()){why=6;}else if(count(0xffc)){why=7;}else if(id==0xffc&&!aa_current()){why=8;}else if(id==0xffc&&!row_clear()){why=9;}else if(id==0xffc&&!mpr_factory_context(&s.route,s.aa)){why=10;}else{why=0;}mp_trace_f("fact",id,why,s.r.factory_calls);if(why)mp_trace_f("fwhy",s.admission|(s.r.phase<<8)|(s.r.view_live<<16)|(s.gfx.report.uncertain<<24),s.gfx.report.status,s.gfx.report.stage);if(why){s.r.factory_lr=((uint32_t)lr&0x0fffffffu)|(why<<28);s.r.factory_rejected++;schedule();return 0;}}
 if(!a7_gfx_prepare(&s.gfx,&s.a.graphics,s.r.owner)){mp_trace_f("fprep",s.gfx.report.status,s.gfx.report.reads,s.gfx.report.bytes);s.page.report.error=211;s.r.factory_rejected++;schedule();return 0;}schedule();
 struct a7_lean_view*v=s.a.record_allocate(1,sizeof(*v));if(!v){s.page.report.error=113;s.r.factory_rejected++;schedule();return 0;}for(unsigned i=0;i<sizeof s.view;i++)((uint8_t*)&s.view)[i]=0;s.view.owner_tid=s.r.owner;s.view_api=s.a.lean;s.view_api.release=own_free;
 if(!a7_lean_construct(v,&s.view_api,&s.view,manager)){s.a.record_release(v);s.page.report.error=114;s.r.factory_rejected++;return 0;}v->graphics=&s.gfx;v->control=&s.page;s.r.view_live=1;s.r.object=(uintptr_t)v;s.r.vptr=v->base[0];s.close_submitted=0;s.view_id=id;s.gone_n=0;s.obs_n=0;s.ms_have=0;s.ms_down=0;s.evf_active=0;mp_trace_f("made",(uint32_t)(uintptr_t)v,v->base[0],id);return v;
}
__attribute__((visibility("default"),noinline))void*A7ProductViewFactory21(uint32_t id,void*manager){
 uintptr_t lr=(uintptr_t)__builtin_return_address(0);if(lp_commit(&s.power,adm_word(&s.power.gate)))return 0;
 void*r=factory_inner(id,manager,lr);lp_sent(&s.power);return r;
}
static void remove_step(void){uninstall_input_hook();hud_hide();
#ifdef A7_LUT_MENU
 if(s.r.phase!=MP_REMOVING)lb_menu_reset();   /* module unload/shutdown: leave a neutral table; sleep itself powers the registers down */
#endif
 s.admission=0;s.r.phase=MP_REMOVING;
 if(++s.remove_ticks>240){hold(40);return;}
#if defined(A7_LUT_MENU) && defined(LB_WATCH)
 if(!lb_reap())return;
#endif
 if(!s.a.refresh()){hold(41);return;}
 if(s.r.error==53){hold(53);return;}if(s.route.report.installed&&!mpr_restore(&s.route)){hold(42);return;}if(s.diagnostic.report.stage==MD_HOLD){hold(72);return;}
 if(s.r.view_live){if(!own_live()){hold(43);return;}if(!s.close_submitted&&!close_page(0)){hold(44);return;}return;}
 if(s.gfx.report.uncertain||s.gfx.layer_live||s.gfx.label_live||s.v7.status){hold(45);return;}
 if(mp_page_needs_tick(&s.page)){mp_page_tick(&s.page);aud_poll();return;}
 if(s.r.registry_added&&!s.r.registry_removed){if(!take()||!registry_ours()||count(0xffc)){hold(46);return;}if(!mp_registry_remove_caught(&s.a.registry,(void*)(uintptr_t)s.a.view_registry_singleton)){hold(47);return;}if(!take()||s.snapshot.selected_count||count(0xffc)){hold(48);return;}s.r.registry_removed=1;}
 if(mp_audio_ui_close(&s.backend)){hold(49);return;}s.r.phase=MP_STOPPED_PINNED;
}
static uint32_t diag_owner(void*p){(void)p;return s.r.owner;}
static int diag_snapshot(void*p,struct a7_menu_snapshot*out){(void)p;if(!take())return 0;*out=s.snapshot;return 1;}
static int diag_own(void*p){(void)p;return own_live();}
static int diag_entry(void*p){(void)p;return mpr_factory_context(&s.route,s.aa);}
static void diagnostic_step(void){
 uint32_t request=__atomic_exchange_n(&s.diagnostic_requested,0,__ATOMIC_ACQ_REL);
 if(request==1){struct md_port p={0,&s.a,&s.page,diag_owner,diag_snapshot,diag_own,close_page,diag_entry,s.route.port.route_literal};if(!md_start(&s.diagnostic,&p))s.r.error=70;}
 if(request==2)md_continue(&s.diagnostic);
 if(md_needs_tick(&s.diagnostic)&&!md_tick(&s.diagnostic))hold(71);
}
static int power_needs_tick(void){uint32_t p=lp_phase(&s.power),e=lp_epoch(&s.power);return (p==LP_CLOSING&&__atomic_load_n(&s.power_ui_epoch,__ATOMIC_ACQUIRE)!=e)||(p==LP_WAKING&&__atomic_load_n(&s.power_wake_epoch,__ATOMIC_ACQUIRE)!=e);}
static void power_ui_step(void){
 uint32_t phase=lp_phase(&s.power),epoch=lp_epoch(&s.power);
 if(s.power_work_epoch!=epoch||s.power_work_phase!=phase){s.power_work_epoch=epoch;s.power_work_phase=phase;s.power_ticks=0;}
 if(!power_needs_tick())return;if(++s.power_ticks>40){hold(80);return;}
 if(!s.a.refresh()){hold(81);return;}
 if(phase==LP_CLOSING){
  hud_hide();
#if defined(A7_LUT_MENU) && defined(LB_WATCH)
  if(!lb_stop_watch(LB_STOP))return;
#endif
  __atomic_store_n(&s.diagnostic_requested,0,__ATOMIC_RELEASE);
  mat_cancel(&s.audio);if(mp_page_needs_tick(&s.page)&&!mp_page_tick(&s.page)){hold(82);return;}
  if(md_needs_tick(&s.diagnostic)){md_abort(&s.diagnostic);if(!md_tick(&s.diagnostic))hold(83);return;}
  if(s.diagnostic.report.stage==MD_HOLD){hold(83);return;}
  if(s.r.view_live){if(!own_live()){hold(84);return;}if(!s.close_submitted&&!close_page(0))hold(85);return;}
  if(s.gfx.report.uncertain||s.gfx.layer_live||s.gfx.label_live||s.v7.status){hold(86);return;}
  if(mp_page_needs_tick(&s.page))return;
  if(!mpr_restore(&s.route)||!mpr_restored_current(&s.route)||!take()||!registry_ours()||count(0xffc)){hold(87);return;}
  __atomic_store_n(&s.power_ui_epoch,epoch,__ATOMIC_RELEASE);
 }else if(phase==LP_WAKING){
  if(s.r.view_live||s.gfx.report.uncertain||s.gfx.layer_live||s.gfx.label_live||s.v7.status||mp_page_needs_tick(&s.page)||md_needs_tick(&s.diagnostic)||!take()||!registry_ours()||count(0xffc)){hold(88);return;}
  int rc=mat_power_observe(&s.audio);if(rc==MAT_BUSY)return;if(rc){hold(89);return;}
  if(!mpr_reinstall(&s.route)){hold(90);return;}
#ifdef A7_LUT_MENU
#ifdef LB_WATCH
  g_ws_failures=0;lb_shutter(0); /* lb_keep resumes the selected table after wake */
#else
  if(g_lut_opt){unsigned saved=g_lut_opt;g_lut_opt=0;lut_restoring=1;lb_menu_set(saved);lut_restoring=0;}
#endif
#endif
  __atomic_store_n(&s.power_wake_epoch,epoch,__ATOMIC_RELEASE);
 }
}
#ifdef A7_NET_LOG
/* ---- read-only loopback-PTP probe: sample /proc/net/tcp + /proc/net/dev and trace listeners.
 * No sockets, no pm writes, no mode changes; appends to the existing flight recorder only. ---- */
#include "netlog_parse.h"
static int nl_read(const char*path,char*buf,int cap){long fd=tsc(5,(long)(uintptr_t)path,0,0);if(fd<0)return -1;int n=0;for(;;){long r=tsc(3,fd,(long)(uintptr_t)(buf+n),(long)(cap-1-n));if(r<=0)break;n+=(int)r;if(n>=cap-1)break;}tsc(6,fd,0,0);buf[n]=0;return n;}
static void netlog_child(void){
 long ppid=tsc(64,0,0,0);
 for(unsigned it=0;it<600;it++){   /* ~10 min cap: a probe must not run for ever */
  if(tsc(64,0,0,0)!=ppid)tsc(248,0,0,0);   /* parent gone: exit */
  struct{long s,ns;}ts={1,0};tsc(162,(long)(uintptr_t)&ts,0,0);
  char buf[2048];
  uint32_t ports[8];unsigned nlisten=0,has15740=0;uint32_t sig=0;
  if(nl_read("/proc/net/tcp",buf,sizeof buf)>0)nl_scan_tcp(buf,ports,8,&nlisten,&has15740,&sig);
  uint32_t wlan=0;
  if(nl_read("/proc/net/dev",buf,sizeof buf)>0)wlan=nl_scan_dev(buf);
  uint32_t cur=(nlisten<<16)|(has15740<<8)|wlan;sig=sig*31u+cur;
  static uint32_t prev=0xffffffffu;
  if(sig!=prev){
   prev=sig;
   mp_trace_q("netl",nlisten,(has15740<<16)|wlan,sig);
   for(unsigned i=0;i<nlisten&&i<8;i++)mp_trace_q("netp",ports[i],0,0);
  }
  if(it%10u==0)mp_trace_q("nethb",nlisten,wlan,it);
 }
 tsc(248,0,0,0);
}
static void netlog_start(void){
 static uint32_t started;
 if(started)return;started=1;
 long pid=tsc(2,0,0,0);   /* fork: the sampler lives independently of the page/power lifecycle */
 if(pid==0){netlog_child();tsc(248,0,0,0);}
 mp_trace_f("netfk",(uint32_t)pid,0,0);
}
#endif
#ifdef A7_MWF_PROBE
/* ---- on-demand in-process MWF lens-drive probe. Resident timer polls /tmp/a7r_mwf_go (content =
 * signed step); only when the flag appears does it fork a SHORT-LIVED child that resolves the
 * exported MWF API in-process, builds the same ObjMsg the stock step path builds (cateId 0x610c,
 * msgId 0x15, params 0x1000=prop 0xD2D1 / 0x1001=step) and calls IssueCommandSync on ObjCamera.
 * No always-fork (service-mode safe), no persistent write beyond the trace. ---- */
extern void*dlsym(void*,const char*);
static int32_t s_mwf_step;
static uint32_t s_mwf_cate=0x610cu,s_mwf_msg=0x15u,s_mwf_p1=0x1000u,s_mwf_p2=0x1001u,s_mwf_type=7u,s_mwf_name=0u;
static const char*s_mwf_names[]={"ObjCamera","ObjRemotePc","ObjMtpRemotePc","ObjRemote","ObjInfraRemote","ObjLens"};
static void mwf_child(void){
 void*gi=(void*)dlsym(0,"_ZN3MWF5ObjIf11GetInstanceEPKciPPv");
 void*is=(void*)dlsym(0,"_ZN3MWF5ObjIf16IssueCommandSyncEPvPNS_6ObjMsgES3_");
 void*mc=(void*)dlsym(0,"_ZN3MWF6ObjMsgC1Ejj");
 void*m0=(void*)dlsym(0,"_ZN3MWF6ObjMsgC1Ev");
 void*ap=(void*)dlsym(0,"_ZN3MWF6ObjMsg8AddParamEjRKNS_5ParamE");
 const char*pcs[4]={
  "_ZN3MWF17ParamStd_TemplateIiLNS_5Param4TypeE7EEC1Ei",
  "_ZN3MWF17ParamStd_TemplateIsLNS_5Param4TypeE5EEC1Es",
  "_ZN3MWF17ParamStd_TemplateItLNS_5Param4TypeE6EEC1Et",
  "_ZN3MWF17ParamStd_TemplateIjLNS_5Param4TypeE8EEC1Ej"};
 unsigned ti=s_mwf_type==5?1u:s_mwf_type==6?2u:s_mwf_type==8?3u:0u;
 void*pi=(void*)dlsym(0,pcs[ti]);
 if(!gi||!is||!mc||!m0||!ap||!pi){mp_trace_f("mwfe",(uint32_t)(uintptr_t)gi,(uint32_t)(uintptr_t)is,(uint32_t)(uintptr_t)pi);tsc(248,0,0,0);}
 void*obj=0;
 const char*nm=s_mwf_names[s_mwf_name<6u?s_mwf_name:0u];
 int gr=((int(*)(const char*,int,void**))(uintptr_t)gi)(nm,0,&obj);
 mp_trace_f("mwfg",(uint32_t)gr,(uint32_t)(uintptr_t)obj,s_mwf_name);
 if(gr==0&&obj){
  unsigned char msg[64],resp[64],pp[16],pv[16];
  ((void(*)(void*,unsigned,unsigned))(uintptr_t)mc)(msg,s_mwf_cate,s_mwf_msg);
  if(ti==0){((void(*)(void*,int))(uintptr_t)pi)(pp,0xD2D1);((void(*)(void*,int))(uintptr_t)pi)(pv,(int)s_mwf_step);}
  else if(ti==1){((void(*)(void*,short))(uintptr_t)pi)(pp,(short)0xD2D1);((void(*)(void*,short))(uintptr_t)pi)(pv,(short)s_mwf_step);}
  else if(ti==2){((void(*)(void*,unsigned short))(uintptr_t)pi)(pp,(unsigned short)0xD2D1);((void(*)(void*,unsigned short))(uintptr_t)pi)(pv,(unsigned short)s_mwf_step);}
  else{((void(*)(void*,unsigned))(uintptr_t)pi)(pp,0xD2D1u);((void(*)(void*,unsigned))(uintptr_t)pi)(pv,(unsigned)s_mwf_step);}
  ((void(*)(void*,unsigned,const void*))(uintptr_t)ap)(msg,s_mwf_p1,pp);
  ((void(*)(void*,unsigned,const void*))(uintptr_t)ap)(msg,s_mwf_p2,pv);
  ((void(*)(void*))(uintptr_t)m0)(resp);
  int rc=((int(*)(void*,void*,void*))(uintptr_t)is)(obj,msg,resp);
  mp_trace_f("mwfr",(uint32_t)rc,(uint32_t)s_mwf_step,s_mwf_cate<<16|s_mwf_msg);
 }
 tsc(248,0,0,0);
}
static void mwf_probe_tick(void){
 static uint32_t div;
 if(++div%5u)return;
 char b[96];
 long fd=tsc(5,(long)(uintptr_t)"/tmp/a7r_mwf_go",0,0);
 if(fd<0)return;
 long n=tsc(3,fd,(long)(uintptr_t)b,95);tsc(6,fd,0,0);
 tsc(10,(long)(uintptr_t)"/tmp/a7r_mwf_go",0,0);   /* unlink: one shot */
 if(n<=0)return;
 b[n]=0;
 uint32_t f[7]={0,0x610cu,0x15u,0x1000u,0x1001u,7u,0u};unsigned nf=0;
 const char*q=b;
 while(nf<7){
  while(*q==' '||*q=='\t'||*q=='\n')q++;
  if(!*q)break;
  int neg=0;if(*q=='-'){neg=1;q++;}
  uint32_t v=0;int any=0;
  while(*q>='0'&&*q<='9'){v=v*10u+(uint32_t)(*q-'0');q++;any=1;}
  if(!any)break;
  f[nf++]=neg?(uint32_t)(-(int32_t)v):v;
 }
 s_mwf_step=(int32_t)f[0];s_mwf_cate=f[1];s_mwf_msg=f[2];s_mwf_p1=f[3];s_mwf_p2=f[4];s_mwf_type=f[5];s_mwf_name=f[6];
 long pid=tsc(2,0,0,0);
 if(pid==0){mwf_child();tsc(248,0,0,0);}
 mp_trace_f("mwfk",(uint32_t)pid,(uint32_t)s_mwf_step,0);
}
#endif
static __attribute__((noinline))void timer_callback(void*record,struct cx_timespec32*due,void*context){(void)due;uintptr_t lr=(uintptr_t)__builtin_return_address(0);
 if(context!=&s||record!=s.queued)return;s.queued=0;s.current=record;s.inside_timer=1;s.r.callbacks++;
 s.r.callback_identity=tid(0)==s.r.owner&&syscall0(20)==s.r.pid&&lr==s.a.expected_return&&*(uint32_t*)((uint8_t*)s.a.manager+32)==1;
 if(!s.r.callback_identity)hold(50);
 else if(s.r.phase==MP_INSTALLING){
  if(!s.a.refresh()||!take()||s.snapshot.selected_count||count(0xffc)){hold(51);}
  else{s.vm=s.snapshot.manager;s.a.route.context=0;s.a.route.tid=tid;s.a.route.owner_tid=s.r.owner;static const char route_literal[]="@VFFC";s.a.route.route_literal=(uintptr_t)route_literal;
   if(!mpr_prepare(&s.route,&s.a.route))hold(52);
   else if(!mp_registry_add_caught(&s.a.registry,(void*)(uintptr_t)s.a.view_registry_singleton))hold(53);
   else{s.r.registry_added=1;if(!take()||!registry_ours()){hold(54);}else{s.r.registry_node=s.snapshot.selected_node;int route_ok=lp_closed(&s.power)?mpr_restore(&s.route):mpr_install(&s.route);if(!route_ok)hold(55);else{s.admission=1;s.r.phase=MP_RESIDENT;install_input_hook();hijack_stock_menu(1);}}}
  }
 }
 else if(s.r.phase==MP_RESIDENT){
#ifdef A7_LUT_MENU
  if(!lut_boot_done&&!lp_closed(&s.power)&&!__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)){
   lut_boot_done=1;
   unsigned opt=0,slot=0;
   if(lut_setting_read(&opt,&slot)){
    lut_saved=opt|(slot<<8);g_lut_slot=slot;
    if(opt){
     lut_restoring=1;unsigned actual=lb_menu_set(opt);lut_restoring=0;
     uint32_t li=lut_item();if(li<V7_ITEM_COUNT)a7_v7_value[li]=(int16_t)actual;
     if(s.page.report.active&&s.v7.status)lb_redraw();
    }
   }
  }
#endif
#ifdef A7_NET_LOG
  netlog_start();   /* forked read-only /proc/net sampler: runs with the page closed and in stock remote modes */
#endif
#ifdef A7_WIFI5G
  w5g_boot_tick();
#endif
#ifdef A7_BULB14
  b14_boot_tick();
#endif
#ifdef A7_V82_PROBE
  v82_probe_tick();
#endif
  if(s.stock_pg_n0&&s.r.view_live&&!stock_page_up()){v7_load_visible();draw(0,s.v7_selected,0xffffffffu,0);}
  if(s.stock_gate_until&&!s.r.view_live&&now_s()>=s.stock_gate_until)hijack_stock_menu(1);   /* the stock menu is up: take view 0xAA back for the next MENU press */
  if(!s.r.view_live&&++s.repatch>=8){s.repatch=0;hijack_stock_menu(1);}if(!s.r.view_live&&++s.auto_ticks>=10){s.auto_ticks=0;hijack_stock_menu(1);}if(s.readonly_check){s.readonly_check=0;hijack_stock_menu(0);}
  if(s.probe_open&&!s.probe_done)probe_stock_open();
  if(__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)){if(md_needs_tick(&s.diagnostic)){md_abort(&s.diagnostic);if(!md_tick(&s.diagnostic))hold(71);}else remove_step();}
  else if(lp_closed(&s.power))power_ui_step();
  else if(s.r.view_live){touch_poll();aud_poll();if(++s.tick_div%3u){}else if(!s.a.refresh()||!own_live()){if(++s.gone_n>=3u)soft_detach();}else if((s.gone_n=0)||!s.page.report.active||s.gfx.report.uncertain){if(!s.close_submitted&&!close_page(0))hold(57);}else if((s.draw_fail=mp_page_tick(&s.page)?0u:s.draw_fail+1u)>=30u)hold(58);   /* a single failed redraw no longer pins the module */else if(!s.gfx.report.post_valid&&s.obs_n<2u){s.obs_n++;a7_gfx_observe(&s.gfx);}}
  else if(mp_page_needs_tick(&s.page)){mp_page_tick(&s.page);aud_poll();}
  if(s.r.phase==MP_RESIDENT&&!lp_closed(&s.power)&&!__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE))diagnostic_step();

	 lb_keep();
#ifdef A7_DOF_PROBE
 dof_probe_tick();   /* resident: keeps running after the shutter closes the menu page */
#endif
#ifdef A7_DOF_BRACKET
  db_tick();
#endif
#ifdef A7_DOF_SWH
  ds_tick();
  fmem_tick();
#endif
#ifdef A7_DOF_CAMNAME
  dof_cam_tick();
#endif
#ifdef A7_TIMED_BULB
  tb_tick();
#endif
  hud_sync();
#ifdef A7_MWF_PROBE
 mwf_probe_tick();   /* on-demand: polls flag, forks only when triggered */
#endif
 }
 else if(s.r.phase==MP_REMOVING)remove_step();
 else if(s.r.phase==MP_HOLD_PINNED&&__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)){if(md_needs_tick(&s.diagnostic)){md_abort(&s.diagnostic);md_tick(&s.diagnostic);}else remove_step();}
 if((s.r.phase==MP_RESIDENT&&(power_needs_tick()||s.stock_gate_until||LUT_BOOT_ALIVE()||W5G_ALIVE()||(!lp_closed(&s.power)&&(s.r.view_live||LB_KEEPING()||DOF_ALIVE()||MWF_ALIVE()||mp_page_needs_tick(&s.page)||md_needs_tick(&s.diagnostic)||__atomic_load_n(&s.diagnostic_requested,__ATOMIC_ACQUIRE)))||__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)))||s.r.phase==MP_REMOVING)if(!schedule())hold(59);
 s.a.remove_locked(head(),record);s.r.records_freed++;s.current=0;s.inside_timer=0;
 {uint32_t st=(s.r.phase<<24)|(s.r.view_live<<16)|(s.page.report.active<<8)|(s.v7.status&0xffu),cv=s.hook_cell?*(volatile uint32_t*)(uintptr_t)s.hook_cell:0u;tr.hb++;
  if(st!=tr.last_state||cv!=tr.last_cell||tr.hb%200u==0){tr.last_state=st;tr.last_cell=cv;mp_trace_f("hb",st,cv,tr.hb);}}
 publish();
}
static int schedule(void){
 int locked=0;int on_ui=tid(0)==s.r.owner;if(!(on_ui&&s.inside_timer)){if(s.a.trylock(mutex()))return 0;locked=1;if(*(uint32_t*)((uint8_t*)s.a.manager+32)){s.a.unlock(mutex());return 0;}}
 if(s.queued){if(locked)s.a.unlock(mutex());return 1;}struct cx_timespec32 t={0};int ok=0;if(!s.a.now(&t)&&t.sec>=0&&t.sec<2147483647&&t.nsec>=0&&t.nsec<1000000000){t.nsec+=(((s.r.view_live||LB_KEEPING()||DOF_ALIVE()||MWF_ALIVE())&&!lp_closed(&s.power))||LUT_BOOT_ALIVE())?100000000:250000000;if(t.nsec>=1000000000){t.sec++;t.nsec-=1000000000;}void*r=s.a.record_allocate(1,24);if(r){s.r.records_allocated++;if(!s.a.insert_locked(head(),r,&t,timer_callback,&s)){s.queued=r;ok=1;if(((uint8_t*)r)[20]){s.a.remove_locked(head(),r);s.r.records_freed++;s.queued=0;ok=0;}}else{s.a.record_release(r);s.r.records_freed++;}}}
 if(locked)s.a.unlock(mutex());return ok;
}
static int start_mode(void*ref,const struct mp_bind*b,uint32_t*adopted,struct mp_report*out,int paused){if(!ref||!b||!adopted||!out||b->version!=1||b->bytes!=48||b->backend_kind>2||!b->owner_tid||tid(0)==b->owner_tid)return 3;*adopted=0;uint32_t zero=0;if(!__atomic_compare_exchange_n(&s.host_busy,&zero,1,0,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED))return 2;
 if(s.initialized){__atomic_store_n(&s.host_busy,0,__ATOMIC_RELEASE);cached(out);return 4;}s.initialized=1;mp_trace_f("start",MP_BUILD,syscall0(20),tid(0));s.r.version=1;s.r.bytes=sizeof s.r;s.r.phase=MP_INSTALLING;s.r.pid=syscall0(20);s.r.owner=b->owner_tid;s.r.backend_kind=b->backend_kind;for(unsigned i=0;i<16;i++)s.r.nonce[i]=b->activation_nonce[i];
 if(paused&&lp_pause(&s.power,1)!=LP_OK){s.r.error=92;s.r.phase=MP_HOLD_PINNED;publish();cached(out);__atomic_store_n(&s.host_busy,0,__ATOMIC_RELEASE);return 92;}
 struct mat_port audioport;struct mp_page_port pageport={0,tid,draw,close_page,stock_page};int rc=0;
 if(!mp_native_bind(&s.a,&s.r.native))rc=20;else if(*(uint32_t*)((uint8_t*)s.a.manager+36)!=s.r.pid)rc=21;else if(mp_audio_host_bind(&s.backend,b->owner_tid,b->backend_kind,b->audio_instance,&audioport))rc=22;else if(mat_init(&s.audio,&audioport,b->owner_tid,b->activation_nonce)||!mp_page_init(&s.page,&pageport,&s.audio,b->owner_tid))rc=23;
 if(!rc){aud_init(&g_aud_menu);s.page.power=&s.power;s.reference=ref;*adopted=1;publish();hijack_stock_menu(1);if(!schedule())rc=24;}
 if(rc){s.r.error=rc;s.r.phase=MP_HOLD_PINNED;if(!s.queued&&!s.backend.ui_calls&&!s.backend.reference_uncertain){int ar=s.backend.guard?mp_audio_host_abort_unpublished(&s.backend):0;if(!ar){s.reference=0;*adopted=0;mp_native_close_unpublished();}}}
 if(!rc)__atomic_store_n(&s.power_bound,1,__ATOMIC_RELEASE);if(rc)publish();cached(out);__atomic_store_n(&s.host_busy,0,__ATOMIC_RELEASE);return rc;
}
static int start(void*ref,const struct mp_bind*b,uint32_t*adopted,struct mp_report*out){return start_mode(ref,b,adopted,out,0);}
static int start_paused(void*ref,const struct mp_bind*b,uint32_t*adopted,struct mp_report*out){return start_mode(ref,b,adopted,out,1);}
static int query(struct mp_report*out){if(!__atomic_load_n(&s.cache_seq,__ATOMIC_ACQUIRE))return 1;int rc=cached(out);if(!rc&&__atomic_load_n(&s.drained,__ATOMIC_ACQUIRE))out->backend_guard=0;return rc;}
static int request_remove(struct mp_report*out){if(!out||query(out)||!out->reference)return 3;lp_fault(&s.power,91);__atomic_store_n(&s.stop_requested,1,__ATOMIC_RELEASE);/* Host only arms the existing qualified original timer. */if(!schedule())return 2;return cached(out);}
static int drain(struct mp_report*out){if(!out||query(out)||!out->reference||tid(0)==out->owner)return 3;uint32_t zero=0;if(!__atomic_compare_exchange_n(&s.host_busy,&zero,1,0,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED))return 2;
 if(s.a.trylock(mutex())){__atomic_store_n(&s.host_busy,0,__ATOMIC_RELEASE);return 2;}int safe=s.r.phase==MP_STOPPED_PINNED&&!s.queued&&!s.current&&!s.r.view_live;s.a.unlock(mutex());int rc=0;
 if(!safe){query(out);rc=1;}else if(!__atomic_load_n(&s.drained,__ATOMIC_ACQUIRE)){rc=mp_audio_host_release(&s.backend);if(!rc)__atomic_store_n(&s.drained,1,__ATOMIC_RELEASE);}
 if(safe)query(out);__atomic_store_n(&s.host_busy,0,__ATOMIC_RELEASE);return rc;/* Independent provider lifetime pin deliberately retained. */}

static int has_sub(const char*s,const char*t){if(!s||!t)return 0;for(;*s;s++){const char*a=s,*b=t;while(*a&&*b&&*a==*b){a++;b++;}if(!*b)return 1;}return 0;}
static int find_owner(void*i,unsigned sz,void*d){(void)sz;struct phdr_info_p{uint32_t addr;const char*name;};const struct phdr_info_p*p=i;if(p->name&&has_sub(p->name,"liba7r_startup_full_v14")){*(uint32_t*)d=p->addr;return 1;}return 0;}
static long sc3(long n,long a,long b,long c){
 register long r0 __asm__("r0")=a;register long r1 __asm__("r1")=b;register long r2 __asm__("r2")=c;
 register long r7 __asm__("r7")=n;__asm__ volatile("svc 0":"+r"(r0):"r"(r0),"r"(r1),"r"(r2),"r"(r7):"memory","cc");
 return r0;
}
static void bootmark(void){
 static const char path[]="/tmp/a7r_menu_ok";
 long fd=sc3(5,(long)(uintptr_t)path,0x241,0644);   /* O_WRONLY|O_CREAT|O_TRUNC */
 if(fd<0)return;
 sc3(4,fd,(long)(uintptr_t)"ok\n",3);              /* write */
 sc3(6,fd,0,0);                                    /* close */
}
static void input_hook(void*event);
static int install_input_hook(void){
 if(s.hook_cell)return 1;
 uint32_t vm=0,vs=0,cur=0,cell=0,w=0;
 extern void*dlsym(void*,const char*);
 s.gfx.report.reads=10;                     /* stage trace: 10..19 */
 if(!s.a.reader){s.gfx.report.reads=11;return 0;}
 void**pvm=(void**)dlsym(0,"pViewManager");
 if(!pvm){s.gfx.report.reads=17;return 0;}
 vm=(uint32_t)(uintptr_t)*pvm;
 s.gfx.report.font_id=(uint32_t)(uintptr_t)pvm;
 if(vm<0x1000u){s.gfx.report.reads=12;return 0;}
 s.gfx.report.before_layers=vm;
 if(!s.a.reader(s.a.reader_context,vm+0x14u,&vs,4)){s.gfx.report.reads=13;return 0;}
 s.gfx.report.before_screens=vs;
 if(!s.a.reader(s.a.reader_context,vs+8u,&w,4)){s.gfx.report.reads=14;return 0;}
 s.gfx.report.after_layers=w;
 cell=vs+0x14u;
 if(!s.a.reader(s.a.reader_context,cell,&cur,4)){s.gfx.report.reads=15;return 0;}
 s.gfx.report.after_screens=cur;
 if(vm<0x1000u||vs<0x1000u||cur<0x1000u){s.gfx.report.reads=16;return 0;}
 *(volatile uint32_t*)(uintptr_t)cell=(uint32_t)(uintptr_t)input_hook;
 s.hook_cell=cell;s.hook_prev=cur;
 s.gfx.report.reads=1;s.gfx.report.label=cell;s.gfx.report.screen=cur;
 return 1;
}
static void uninstall_input_hook(void){
 if(!s.hook_cell)return;
 if(*(volatile uint32_t*)(uintptr_t)s.hook_cell==(uint32_t)(uintptr_t)input_hook)
  *(volatile uint32_t*)(uintptr_t)s.hook_cell=s.hook_prev;
 s.hook_cell=0;s.gfx.report.reads=2;
}
static void input_hook(void*event){
 struct a7_gfx_report*R=&s.gfx.report;
 R->bytes++;R->destroy_tid=tid(0);              /* diagnostics: hook calls, hook thread (compare with owner_tid) */
#ifdef A7_TIMED_BULB
 tb_hook_poll();   /* 调度失效保障：输入事件到达时也推进一次定时B门收口（仅非 CG_IDLE 时做事） */
#endif
 if(event&&s.a.lean.event_id&&!s.v7.status){uint32_t eid0=s.a.lean.event_id(event);if(eid0==0x15010022u)lb_watch_kick();mp_trace("hk0",eid0,tid(0),0);}
 if(event&&s.a.lean.event_id&&s.v7.status){
  uint32_t eid=s.a.lean.event_id(event);mp_trace("hk",eid,tid(0),s.v7.status);
  if(eid!=0x11013008u)R->font_id=eid;            /* last non-touch event id (are keys visible here?) */
  else{
   R->reads++;                                   /* touch frames seen */
   uint32_t pl=*(volatile uint32_t*)((uint8_t*)event+12);mp_trace("tpraw",0,pl,0);
   if(pl>=0x1000u){
    uint32_t vec=*(volatile uint32_t*)(uintptr_t)pl;
    if(vec>=0x1000u){
     uint32_t beg=*(volatile uint32_t*)(uintptr_t)vec,end=*(volatile uint32_t*)(uintptr_t)(vec+4u);
     if(end>beg&&end-beg<=32u){
      for(uint32_t it=beg;it<end;it+=4u){
       uint32_t p=*(volatile uint32_t*)(uintptr_t)it;
       if(p<0x1000u)continue;
       if(*(volatile uint32_t*)(uintptr_t)(p+4u)!=6u)continue;
       uint32_t data=*(volatile uint32_t*)(uintptr_t)(p+0x10u),nb=*(volatile uint32_t*)(uintptr_t)(p+0x14u);
       if(nb!=24u||data<0x1000u)break;
       int32_t st=*(volatile int32_t*)(uintptr_t)(data+8u);
       int32_t x=*(volatile int16_t*)(uintptr_t)(data+6u),y=*(volatile int16_t*)(uintptr_t)(data+4u);
       R->before_layers=(uint32_t)x;R->before_screens=(uint32_t)y;R->after_layers=(uint32_t)st;if(s.tp_n<20u){s.tp_n++;mp_trace_f("tp",((uint32_t)x<<16)|((uint32_t)y&0xffffu),(uint32_t)st,s.tp_n);}
       unsigned low=(unsigned)st&0xfu;
       if(low==1u)v7_touch_down(x,y);
       else if(low==0u||low==2u||low==3u){R->dirty++;v7_touch_up(x,y);}
       break;
      }
     }
    }
   }
  }
 }
 if(s.hook_prev)((void(*)(void*))(uintptr_t)s.hook_prev)(event);
}
int mp_view_content_open(void){
 if(s.v7.status)return 1;
 if(!s.boot_marked){s.boot_marked=1;bootmark();}
 uint32_t w=s.gfx.before.widget;
 if(!w)return 0;
 a7_v7_values_reset();qe_load();v7_real_load();s.qe_mode=0;s.qe_reset_arm=0;s.lp_ticks=0;s.lp_fired=0;s.hook_down_ok=0;s.pm_pend=0;v7_quick_guided=1u;
#ifdef A7_TIMED_BULB
 ext_prefs_load();
#endif
#ifdef A7_DOF_SWH
 {uint32_t si=ds_step_item();if(si<V7_ITEM_COUNT)a7_v7_value[si]=(int16_t)ds_step_opt;}
#endif
#ifdef A7_LUT_MENU
 {uint32_t li=lut_item();if(li<V7_ITEM_COUNT)a7_v7_value[li]=(int16_t)g_lut_opt;}   /* page open resets the display copy; the chosen cast survives (e.g. across a capture) */
#endif
#ifdef A7_WIFI5G
 {uint32_t wi=w5g_item();if(wi<V7_ITEM_COUNT)a7_v7_value[wi]=(int16_t)w5g_display_val();}
#endif
#ifdef A7_BULB14
 b14_refresh();
#endif
#ifdef A7_DOF_CAMNAME
 {uint32_t ni=nm_item();if(ni<V7_ITEM_COUNT)a7_v7_value[ni]=(int16_t)dof_menu_mode();}
#endif
#ifdef A7_TIMED_BULB
 {uint32_t si=tb_sec_item();if(si<V7_ITEM_COUNT)a7_v7_value[si]=(int16_t)(tb_sec_saved<TB_CUSTOM_COUNT?tb_sec_saved:0);uint32_t ti=tb_item();if(ti<V7_ITEM_COUNT)a7_v7_value[ti]=(int16_t)tb_opt_saved;uint32_t ci=tb_cont_item();if(ci<V7_ITEM_COUNT)a7_v7_value[ci]=(int16_t)tb_cont_mode;}
#endif
 {uint32_t ai=aud_item();if(ai<V7_ITEM_COUNT)a7_v7_value[ai]=(int16_t)aud_display_val();}
#ifdef A7_DOF_PROBE
 dof_probe_start();
#endif
#ifdef A7_LUT_BLIND
 a7_rail=6u;   /* the stock-menu tab has one row only: the rest of the screen shows the live view, which is what the blind-write test is about */
#endif
#ifdef A7_LUT_PROBE
 if(!g_lp_on)lp_start();
#endif
#ifdef A7_LUT_BLIND
 if(!g_lb_on){lut_blind_init(&g_lb,&lb_io,1);g_lb_on=1;mp_trace_f("lutbl",lut_blind_steps(),(uint32_t)MP_BUILD,0);}
#endif
s.pm_hint_item=0;s.stock_pg_n0=0;s.live_div=0;   /* a fresh page: no stock page is above it */
 int rc=a7_gfx_create_caught(&s.gfx);
 s.v7.status=rc;mp_trace_f("copen",(uint32_t)rc,s.gfx.report.status,s.gfx.report.stage);
 {uint32_t cv=s.hook_cell?*(volatile uint32_t*)(uintptr_t)s.hook_cell:0u;mp_trace_f("cell",cv,(uint32_t)(uintptr_t)input_hook,s.hook_prev);}
 /* gfx.report is left exactly as a7_gfx_create wrote it: destroy/observe compare against report.layer and report.screen */
 return rc;
}
void mp_view_content_close(void){
#ifdef A7_LUT_PROBE
 if(g_lp_on)lut_probe_abort(&g_lp);
#endif
#ifdef A7_LUT_BLIND
 if(g_lb_on)lut_blind_abort(&g_lb);
#endif
if(s.tp_forced){tp_event_sw(0);s.tp_forced=0;mp_trace_f("tpf2",tp_flags(),0,0);}mp_trace_f("cclose",s.v7.status,s.gfx.report.status,s.gfx.report.uncertain);if(s.v7.status){int rc=a7_gfx_destroy_caught(&s.gfx);mp_trace_f("cdone",(uint32_t)rc,s.gfx.report.status,s.gfx.report.uncertain);s.v7.status=0;}}
static int diagnostic_request(uint32_t op,struct mp_report*out){if(lp_closed(&s.power)||!out||query(out)||out->phase!=MP_RESIDENT||(op!=1&&op!=2))return 3;
 if(op==2&&!s.probe_done){s.probe_open=1;if(!schedule())return 2;return cached(out);}
 if(op==1&&!s.probe_done){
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
  if(!schedule())return 2;return cached(out);}
 if((op==1&&out->diagnostic.stage)||(op==2&&out->diagnostic.stage!=MD_PAUSE_OWN&&out->diagnostic.stage!=MD_PAUSE_STOCK))return 4;
 uint32_t zero=0;if(!__atomic_compare_exchange_n(&s.diagnostic_requested,&zero,op,0,__ATOMIC_RELEASE,__ATOMIC_RELAXED))return 2;if(!schedule())return 2;return cached(out);
}
static int diagnostic_snapshot(uint32_t index,uint32_t offset,uint8_t*out,uint32_t capacity,uint32_t*copied){if(!out||!copied||index>3||!capacity||capacity>8192||offset>=sizeof(struct a7_menu_snapshot)||!__atomic_load_n(&s.cache_seq,__ATOMIC_ACQUIRE)||!s.a.manager)return 3;*copied=0;
 if(s.a.trylock(mutex()))return 2;uint32_t stage=s.diagnostic.report.stage;
 /* Only immutable completed snapshots may be streamed over multiple host
  * requests. Slot 3 is scratch until DONE/HOLD; stock slot 2 repeats while
  * waiting for both stock views to materialize. */
 int stable=index==0||(index==1&&stage>=MD_PAUSE_OWN)||(index==2&&stage>=MD_PAUSE_STOCK)||(index==3&&(stage==MD_DONE||stage==MD_HOLD));
 if(!stable||!(s.diagnostic.report.snapshots&(1u<<index))){s.a.unlock(mutex());return 1;}uint32_t n=sizeof(struct a7_menu_snapshot)-offset;if(n>capacity)n=capacity;const uint8_t*p=(const void*)&s.diagnostic.snap[index];for(unsigned i=0;i<n;i++)out[i]=p[offset+i];*copied=n;s.a.unlock(mutex());return 0;}
static const struct mp_api api={1,sizeof(struct mp_api),MP_BUILD,start,query,request_remove,drain,diagnostic_request,diagnostic_snapshot};
__attribute__((visibility("default")))const struct mp_api*a7r_menu_product_v21(void){return &api;}
static const struct mp_api boot_api={1,sizeof(struct mp_api),MP_BUILD,start_paused,query,request_remove,drain,diagnostic_request,diagnostic_snapshot};
__attribute__((visibility("default")))const struct mp_api*a7r_menu_bootstrap_v21(void){return &boot_api;}

static int power_identity(const uint8_t*id){if(!id||!__atomic_load_n(&s.power_bound,__ATOMIC_ACQUIRE)||tid(0)==s.r.owner||__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE))return 0;uint8_t diff=0;for(unsigned i=0;i<16;i++)diff|=id[i]^s.r.nonce[i];return !diff;}
static int power_pause(const uint8_t*id,uint32_t epoch){
 if(!power_identity(id))return LP_STATE;int r=lp_pause(&s.power,epoch);
 if(r==LP_BUSY||r==LP_ERROR||r==LP_STATE||r==LP_STALE)return r;
 if(power_needs_tick()&&!schedule())return LP_BUSY;return r;
}
static int power_resume(const uint8_t*id,uint32_t epoch){
 if(!power_identity(id))return LP_STATE;int r=lp_resume(&s.power,epoch);
 if(r==LP_BUSY||r==LP_ERROR||r==LP_STATE||r==LP_STALE)return r;
 if(power_needs_tick()&&!schedule())return LP_BUSY;return r;
}
static int power_query(struct mp_power_report*out){
 if(!out||!__atomic_load_n(&s.power_bound,__ATOMIC_ACQUIRE)||tid(0)==s.r.owner)return LP_STATE;
 uint32_t zero=0;if(!__atomic_compare_exchange_n(&s.host_busy,&zero,1,0,__ATOMIC_ACQUIRE,__ATOMIC_RELAXED))return LP_BUSY;
 if(s.a.trylock(mutex())){__atomic_store_n(&s.host_busy,0,__ATOMIC_RELEASE);return LP_BUSY;}
 struct mp_report cached_ui;if(cached(&cached_ui)){s.a.unlock(mutex());__atomic_store_n(&s.host_busy,0,__ATOMIC_RELEASE);return LP_BUSY;}
 for(unsigned i=0;i<sizeof*out;i++)((uint8_t*)out)[i]=0;
 out->abi=1;out->bytes=sizeof*out;out->build=MP_BUILD;out->pid=cached_ui.pid;out->owner=cached_ui.owner;out->error=cached_ui.error;
 out->ui_epoch=__atomic_load_n(&s.power_ui_epoch,__ATOMIC_ACQUIRE);out->wake_epoch=__atomic_load_n(&s.power_wake_epoch,__ATOMIC_ACQUIRE);
 out->route_suspended=cached_ui.route.restored;out->view_live=cached_ui.view_live;out->transaction_pending=cached_ui.page.active||(cached_ui.audio.state!=MAT_IDLE&&cached_ui.audio.state!=MAT_DONE&&cached_ui.audio.state!=MAT_FAILED);out->reference_retained=cached_ui.reference&&cached_ui.backend_guard;
 uint32_t phase=lp_phase(&s.power),epoch=lp_epoch(&s.power);
 int candidate=(phase==LP_CLOSING&&out->ui_epoch==epoch)||(phase==LP_WAKING&&out->wake_epoch==epoch)||phase==LP_PARKED;
 /* Only a closed gate + completed UI epoch permits reading live UI fields.
  * Otherwise a factory or destructor may still run outside the timer mutex;
  * the coherent cached report is informational and proves no callback return. */
 int safe=0;
 if(candidate&&(adm_word(&s.power.gate)&3)==1&&!*(volatile uint32_t*)((uint8_t*)s.a.manager+32)){
  int returned=!s.queued&&!s.current&&!s.inside_timer;
  safe=returned&&!s.r.view_live&&!mp_page_needs_tick(&s.page)&&!md_needs_tick(&s.diagnostic)&&!s.gfx.report.uncertain&&!s.gfx.layer_live&&!s.gfx.label_live&&!s.v7.status&&s.r.phase==MP_RESIDENT&&!s.r.error;
  out->callback_returned=returned;out->route_suspended=s.route.report.restored;out->view_live=s.r.view_live;out->transaction_pending=mp_page_needs_tick(&s.page);out->error=s.r.error;
 }
 /* Capture all live UI facts before opening admission. No live UI reads
  * occur after lp_open; a new factory may then legitimately start. */
 if(safe&&phase==LP_CLOSING)lp_park(&s.power,epoch);
 if(safe&&phase==LP_WAKING)lp_open(&s.power,epoch);
 out->control.abi=1;out->control.bytes=sizeof out->control;out->control.build=MP_BUILD;lp_report(&s.power,&out->control);
 out->control.local_drained=safe&&out->control.phase==LP_PARKED&&out->ui_epoch==out->control.epoch;
 out->control.resume_qualified=out->control.phase==LP_ACTIVE&&out->wake_epoch==out->control.epoch&&out->control.epoch&&!(out->control.word&3);
 s.a.unlock(mutex());
 /* lp_open needs an empty timer queue, so queue one tick per open here: it restores the
  * saved film and the keeper without the menu. If busy, the owner's next 20 ms poll retries. */
 static uint32_t ticked;
 if(out->control.phase==LP_ACTIVE&&ticked!=out->control.epoch&&schedule())ticked=out->control.epoch;
 __atomic_store_n(&s.host_busy,0,__ATOMIC_RELEASE);return LP_OK;
}
static const struct mp_power_api power_api={1,sizeof(struct mp_power_api),MP_BUILD,power_pause,power_resume,power_query};
__attribute__((visibility("default")))const struct mp_power_api*a7r_menu_power_v21(void){return &power_api;}
__attribute__((used)) static const char a7r_probe_marker[]="A7R-PROBE-MARKER-9";
