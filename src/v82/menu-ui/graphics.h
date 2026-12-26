#ifndef A7_GRAPHICS_H
#define A7_GRAPHICS_H
#include <stdint.h>
#include <stddef.h>
#include "menu_snapshot.h"
#define A7_LAYER_ID 0xa7ffc007u
#define A7_HUD_LAYER_ID 0xa7ffc008u   /* 拍摄期迷你 HUD 独立图层，仅菜单关闭时短暂存在 */
#define A7_GFX_MAX 128
#define A7_GFX_LABELS 44   /* 40 UI labels + 4 full-screen scrim bands (44 labels verified safe on camera/emulator) */
#define A7_GFX_FONTS 14   /* font records: size x colour, created in a7_gfx_create */
/* page geometry shared by graphics.c (drawing) and product.c (touch hit tests), px on the 640 x 480 plane */
#define A7_TAB_X0 1           /* tab bar: 7 tabs of A7_TAB_W px, A7_TAB_H px high (y 32..63 clears A7R3 top touch deadzone y<32) */
#define A7_TAB_W 91
#define A7_TAB_H 64
#define A7_ROW0 68            /* first list row / first quick card */
#define A7_LIST_ROWS 7        /* list page: rows of A7_LIST_PITCH px, cards x 12..628 */
#define A7_LIST_PITCH 47
#define A7_QUICK_COLS 3       /* quick page: 3 x 3 cards, pitch 208 x 106 px from x = 12 */
#define A7_QUICK_X0 12
#define A7_QUICK_PITCH_X 208
#define A7_QUICK_PITCH_Y 106
#define A7_STRIP_X 12         /* option / group strip: 3 segments of 205 px */
#define A7_STRIP_W 205
#define A7_STRIP_Y 402
#define A7_STRIP_H 34
struct a7_gfx_entry{uint32_t id,object;};
struct a7_gfx_snapshot{uint32_t status,reads,bytes,layers,screens,widget,engine,resource;
 struct a7_gfx_entry layer[A7_GFX_MAX],screen[A7_GFX_MAX];};
struct a7_gfx_api{
 a7_menu_read reader;void*reader_context;uint32_t widget_global,engine_global,resource_global,default_id,hidden_id,invisible_id;
 void*(*allocate)(size_t);void(*release)(void*);
 void*(*layer_create)(void*,const uint32_t*);void*(*layer_dtor)(void*);void(*layer_active)(void*,int);
 void*(*label_ctor)(void*);void*(*label_dtor)(void*);void(*label_layer)(void*,const uint32_t*);
 void(*label_size)(void*,float,float);void(*label_position)(void*,const float*);void(*label_text)(void*,const char*);void(*label_font)(void*,uint32_t);
 void*(*font_ctor)(void*);void*(*font_dtor)(void*);void(*font_resource)(void*,uint32_t);void(*font_size)(void*,uint8_t);void(*font_color)(void*,const void*);
 void*(*record_ctor)(void*);void*(*record_dtor)(void*);uint32_t(*record_id)(void*);int(*font_create)(const void*,void*);
 void(*label_trunc)(void*,int);   /* GEN_Label::setTruncation, NULL-safe in graphics.c */
};
struct a7_gfx_report{uint32_t version,stage,status,exception,uncertain,owner_tid,create_tid,destroy_tid,thread_errors;
 uint32_t pre_valid,post_valid,restored,layer,screen,label,font_id,constructed,active,destructed,dirty;
 uint32_t before_layers,before_screens,after_layers,after_screens,reads,bytes;};
struct a7_gfx_context{struct a7_gfx_api api;struct a7_gfx_report report;struct a7_gfx_snapshot before,work,pre_destroy;
 void*layer;void*label;void*labels[A7_GFX_LABELS];char text[A7_GFX_LABELS][64];uint32_t records[A7_GFX_FONTS][2],fontbuf[A7_GFX_FONTS][18],font_ids[A7_GFX_FONTS];uint32_t font_live,record_live,label_live,layer_live;};
#ifdef __cplusplus
extern "C" {
#endif
int a7_gfx_snapshot(const struct a7_gfx_api*,struct a7_gfx_snapshot*);
int a7_gfx_prepare(struct a7_gfx_context*,const struct a7_gfx_api*,uint32_t);
int a7_gfx_create(struct a7_gfx_context*);
extern uint32_t a7_rail, a7_group, a7_top;   /* page state: rail entry 0..6, group of the category, first visible row of the list */
extern uint32_t a7_last_key;       /* debug readout of the last key-class event id */
extern int16_t a7_v7_value[];        /* live copy of the quick-page item values (UI only; reset on every page open) */
void a7_v7_values_reset(void);
extern const char *a7_hint_text;    /* set: shown in the hint row instead of the description of the selected item (prompts of the quick-page editor) */
extern const char *a7_strip_text;   /* set: on the quick page the option strip is replaced by this single highlighted entry */
extern uint8_t a7_qe_mode;          /* 0 normal, 1/2 quick-page edit mode: tab 0 shows orange "取消" */
int a7_gfx_destroy(struct a7_gfx_context*);
void a7_gfx_observe(struct a7_gfx_context*);
int a7_gfx_update(struct a7_gfx_context*,uint32_t,uint32_t,uint32_t);
int a7_gfx_update_caught(struct a7_gfx_context*,uint32_t,uint32_t,uint32_t);
int a7_gfx_create_caught(struct a7_gfx_context*);
int a7_gfx_destroy_caught(struct a7_gfx_context*);
struct a7_hud_context{struct a7_gfx_api api;uint32_t owner_tid,live,exception;void*layer;void*labels[2];uint32_t records[2][2],fontbuf[2][18],font_ids[2];char text[64];};
int a7_hud_show(struct a7_hud_context*,const struct a7_gfx_api*,uint32_t,const char*);
int a7_hud_hide(struct a7_hud_context*);
int a7_hud_show_caught(struct a7_hud_context*,const struct a7_gfx_api*,uint32_t,const char*);
int a7_hud_hide_caught(struct a7_hud_context*);
#ifdef __cplusplus
}
#endif
#endif
