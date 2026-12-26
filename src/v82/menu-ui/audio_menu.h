#ifndef MENU_AUDIO_MENU_H
#define MENU_AUDIO_MENU_H
#include "audio_transaction.h"
#include <stdint.h>
/* 自定义快门音菜单胶水: 最后确认值 + 异步终态 + 失败恢复重试。
 * product.c 与宿主测试 test_audio_menu.c 共用本头, 保证被测逻辑与设备逻辑同一份。
 * 选项: 0=关, 1=槽位1(胶片), 2=槽位2(电子), 3=重新读取SD(一次性动作, 不改变确认值)。 */
enum {AUD_EVENT_NONE=0,AUD_EVENT_DONE=1,AUD_EVENT_FAILED=2};
enum {AUD_OPT_MAX=3u,AUD_OPT_UNKNOWN=-1};
struct aud_menu {
 int32_t confirmed;     /* 最后确认的菜单选项 0..2; -1 = 未知 */
 uint32_t pending_seq;  /* 在途 request_seq; 0 = 无 */
 uint32_t term_seq;     /* 已处理的最近终态 request_seq (去重) */
 uint32_t last_rc;      /* 最近一次 aud_apply 的提交/忙 rc */
 uint32_t fail_code;    /* 最近一次终态失败的错误码 */
 uint32_t fail_ticks;   /* 失败提示倒计时 */
};
static inline void aud_init(struct aud_menu*st){if(!st)return;st->confirmed=AUD_OPT_UNKNOWN;st->pending_seq=st->term_seq=st->last_rc=st->fail_code=0;st->fail_ticks=0;}
static inline int aud_term(uint32_t state){return state==MAT_IDLE||state==MAT_DONE||state==MAT_FAILED;}
static inline uint32_t aud_asset(unsigned opt){static const uint32_t map[4]={0u,2u,3u,1u};return opt<=AUD_OPT_MAX?map[opt]:0xffffffffu;}
/* 消费新终态(按 request_seq 去重): DONE 且 completed 时确认 target(0..2); FAILED 记错误码。
 * 空闲时的新鲜查询把确认值刷新为后端实际值; 忙时不刷新(保留确认值)。
 * 返回 AUD_EVENT_DONE/FAILED(本轮新消费), 否则 AUD_EVENT_NONE。 */
static inline uint32_t aud_sync(struct aud_menu*st,const struct mat_report*r){
 if(!st||!r||!r->version)return AUD_EVENT_NONE;
 uint32_t ev=AUD_EVENT_NONE;
 if(r->request_seq&&r->request_seq!=st->term_seq&&(r->state==MAT_DONE||r->state==MAT_FAILED)){
  st->term_seq=r->request_seq;
  if(r->state==MAT_DONE){if(r->completed&&r->target<=2u)st->confirmed=(int32_t)r->target;ev=AUD_EVENT_DONE;}
  else{st->fail_code=r->code;st->fail_ticks=30u;ev=AUD_EVENT_FAILED;}
  if(st->pending_seq==r->request_seq)st->pending_seq=0;
 }
 if(aud_term(r->state)&&r->query_fresh&&r->observed_desired<=2u)st->confirmed=(int32_t)r->observed_desired;
 return ev;
}
/* 显示选项: -1 = 未知(绘制端映射为越界值显示"—"), 否则最后确认值。忙时/失败后均为确认值。 */
static inline int32_t aud_display(const struct aud_menu*st){return st?st->confirmed:AUD_OPT_UNKNOWN;}
/* 菜单单元格值: 未知映射为越界值, 绘制端(graphics.c)对 v>=ocount 显示「—」。 */
static inline unsigned aud_cell(int32_t d){return d<0?0xffffu:(unsigned)d;}
/* 提交候选 opt, 返回应显示的选项(恒为确认值或未知; 候选值只在终态 DONE 后生效)。
 * seq 指向页面序号, 0xffffffff = 通道未绑定。忙时不重复提交(mat_submit 返回 MAT_BUSY)。
 * 成功只推进 seq 并记录 pending_seq; 失败不改变确认值, 原选项可重试。 */
static inline int32_t aud_apply(struct aud_menu*st,struct mat_context*ctx,unsigned opt,uint32_t*seq){
 if(!st||!ctx||!seq)return AUD_OPT_UNKNOWN;
 aud_sync(st,&ctx->report);
 if(opt>AUD_OPT_MAX)return st->confirmed;
 if(*seq==0xffffffffu){st->last_rc=MAT_BAD;st->fail_ticks=30u;return st->confirmed;}
 int rc=mat_submit(ctx,aud_asset(opt),*seq+1u);
 st->last_rc=(uint32_t)rc;
 if(rc){if(rc!=MAT_BUSY)st->fail_ticks=30u;return st->confirmed;}
 *seq+=1u;st->pending_seq=*seq;
 return st->confirmed;
}
#endif
