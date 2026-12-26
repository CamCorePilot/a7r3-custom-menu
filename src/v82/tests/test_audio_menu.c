#include "audio_menu.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
/* test_audio_menu: 自定义快门音菜单胶水层宿主测试。
 * 使用与 product.c 完全相同的 audio_menu.h 逻辑 + 真实 audio_transaction.c 状态机,
 * 模拟调度端口(不含真实屏幕)。复现 REVIEW_CODEX_V8_W5G_AUDIO.md 第3项两个场景:
 *  A) 初始 desired=1, 选择刷新后忙时显示值不得变 0(保留确认值), 后端仍为 1;
 *  B) 后端 phase=6 时提交 rc=0, 终态 MAT_FAILED code=0x203, 确认值保留且原选项可重试。 */
static unsigned checks;static void ok(int x){checks++;if(!x){fprintf(stderr,"FAIL %u\n",checks);exit(1);}}
struct model{uint32_t tid,calls,lastop,closed_ack;int revoke_busy,rebind_busy,query_busy,finalize,off,query_error,invalid_report,rebind_error_after_effect;struct mat_observation o;};
static uint32_t tid(void*p){return((struct model*)p)->tid;}
static int port(void*p,const struct mat_request*q,struct mat_observation*out){struct model*m=p;m->calls++;m->lastop=q->op;
 if(q->op==5){m->o.gate|=1;if(m->revoke_busy){m->revoke_busy=0;return 2;}*out=m->o;return 1;}
 if(q->op==6){ok(m->closed_ack);ok((m->o.gate&3)==1);if(m->rebind_busy){m->rebind_busy=0;return 2;}m->o.control=q->control;m->off=q->asset==0;for(unsigned i=0;i<16;i++)m->o.snapshot_nonce[i]=q->nonce[i];m->o.desired=q->asset==1?m->o.desired:q->asset?q->asset-1:0;m->o.rebinding=1;*out=m->o;if(m->rebind_error_after_effect){m->rebind_error_after_effect=0;return 0x101;}return 1;}
 ok(q->op==2);if(m->query_error){int e=m->query_error;m->query_error=0;return e;}if(m->query_busy){m->query_busy=0;return 2;}m->closed_ack=(m->o.gate&3)==1&&m->o.owner_phase==1&&!m->o.posted;
 if(m->finalize&&m->o.rebinding){m->o.rebinding=0;if(!m->off){m->o.gate=0;m->o.qualified=1;m->o.generation++;}}*out=m->o;if(m->invalid_report){out->valid=0;m->invalid_report=0;}return 0;
}
static void init(struct mat_context*c,struct model*m){memset(m,0,sizeof(*m));m->tid=392;m->o.valid=1;m->o.control=20;m->o.phase=2;m->o.owner_phase=1;m->o.desired=1;m->o.generation=4;m->o.qualified=1;uint8_t seed[16]={0x72,0x42,0x11};struct mat_port p={m,tid,port};ok(mat_init(c,&p,392,seed)==0);}
static void tick(struct mat_context*c,struct model*m){unsigned before=m->calls;mat_tick(c);ok(m->calls<=before+1);}
static void drive(struct mat_context*c,struct model*m){for(unsigned i=0;i<40&&!aud_term(c->report.state);i++)tick(c,m);ok(aud_term(c->report.state));}
int main(void){
 struct mat_context c;struct model m;struct aud_menu st;uint32_t seq;
 /* 1) 资产映射与越界防护: 菜单 0/1/2/3 -> 事务 0/2/3/1 */
 ok(aud_asset(0)==0&&aud_asset(1)==2&&aud_asset(2)==3&&aud_asset(3)==1&&aud_asset(4)==0xffffffffu);
 /* 2) 未知状态: 无确认值且无新鲜查询 -> 显示未知(越界值绘制为「—」); 通道未绑定拒绝提交 */
 aud_init(&st);seq=0xffffffffu;
 ok(aud_display(&st)==AUD_OPT_UNKNOWN&&aud_cell(aud_display(&st))==0xffffu);
 init(&c,&m);
 ok(aud_apply(&st,&c,2,&seq)==AUD_OPT_UNKNOWN&&st.last_rc==MAT_BAD&&seq==0xffffffffu&&!m.calls);
 /* 3) 新鲜查询把确认值刷新为后端实际值; 空闲态不产生终态事件 */
 ok(mat_observe(&c)==0&&c.report.query_fresh&&c.report.observed_desired==1);
 ok(aud_sync(&st,&c.report)==AUD_EVENT_NONE&&aud_display(&st)==1);
 /* 4) 审查场景 A: desired=1 时选择「重新读取SD」(asset 1): 忙时显示值保持 1 不变 0 */
 seq=0;m.finalize=1;
 ok(aud_apply(&st,&c,3,&seq)==1&&seq==1&&st.pending_seq==1&&aud_display(&st)==1);
 ok(aud_apply(&st,&c,3,&seq)==1&&st.last_rc==MAT_BUSY&&seq==1&&st.pending_seq==1);   /* 忙时不重复提交 */
 drive(&c,&m);
 ok(c.report.state==MAT_DONE&&c.report.completed&&c.report.target<=1u);
 ok(aud_sync(&st,&c.report)==AUD_EVENT_DONE&&aud_display(&st)==1&&st.pending_seq==0);
 ok(aud_sync(&st,&c.report)==AUD_EVENT_NONE&&st.term_seq==1);   /* 同一终态按 request_seq 去重 */
 m.o.desired=0;ok(mat_observe(&c)==0);
 ok(aud_sync(&st,&c.report)==AUD_EVENT_NONE&&aud_display(&st)==0);   /* 空闲新鲜查询刷新确认值 */
 /* 5) 忙时保留确认值: 在途事务中即使 report 带新鲜字段也不得覆盖 */
 ok(aud_apply(&st,&c,2,&seq)==0&&seq==2&&st.pending_seq==2);
 tick(&c,&m);ok(!aud_term(c.report.state));
 c.report.query_fresh=1;c.report.observed_desired=2;
 ok(aud_sync(&st,&c.report)==AUD_EVENT_NONE&&aud_display(&st)==0);
 drive(&c,&m);
 ok(c.report.state==MAT_DONE&&c.report.completed&&c.report.target==2);
 ok(aud_sync(&st,&c.report)==AUD_EVENT_DONE&&aud_display(&st)==2&&st.pending_seq==0);   /* DONE 确认 target */
 /* 6) 审查场景 B: 后端 phase=6 关闭态: 提交 rc=0, 终态 MAT_FAILED code=0x203, 确认值保留且可原样重试 */
 init(&c,&m);aud_init(&st);seq=0;
 ok(mat_observe(&c)==0&&c.report.observed_desired==1);
 ok(aud_sync(&st,&c.report)==AUD_EVENT_NONE&&aud_display(&st)==1);
 m.o.phase=6;
 ok(aud_apply(&st,&c,2,&seq)==1&&st.last_rc==MAT_OK&&seq==1&&st.pending_seq==1&&aud_display(&st)==1);   /* 候选值不立即生效 */
 drive(&c,&m);
 ok(c.report.state==MAT_FAILED&&c.report.code==MAT_CLOSED);
 ok(aud_sync(&st,&c.report)==AUD_EVENT_FAILED&&st.fail_code==MAT_CLOSED&&st.fail_ticks>0);
 ok(aud_display(&st)==1&&st.pending_seq==0);   /* 失败恢复: 确认值保留, 在途清零 */
 ok(aud_apply(&st,&c,2,&seq)==1&&st.last_rc==MAT_OK&&seq==2&&st.pending_seq==2);   /* 原选项重试被接受 */
 drive(&c,&m);
 ok(c.report.state==MAT_FAILED&&c.report.code==MAT_CLOSED);
 ok(aud_sync(&st,&c.report)==AUD_EVENT_FAILED&&st.term_seq==2&&st.fail_code==MAT_CLOSED&&aud_display(&st)==1);
 /* 7) 越界候选不提交不改状态 */
 uint32_t calls=m.calls;
 ok(aud_apply(&st,&c,9,&seq)==1&&m.calls==calls&&seq==2);
 printf("AUDIO_MENU tests passed %u assertions\n",checks);return 0;}
