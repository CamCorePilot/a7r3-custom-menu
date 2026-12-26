#include "graphics.h"
#include "v7_screen.h"
extern "C" int a7_gfx_create_caught(struct a7_gfx_context*c){try{return a7_gfx_create(c);}catch(...){c->report.exception=1;c->report.uncertain=1;c->report.status=90;return 0;}}
extern "C" int a7_gfx_destroy_caught(struct a7_gfx_context*c){try{return a7_gfx_destroy(c);}catch(...){c->report.exception=1;c->report.uncertain=1;c->report.status=91;return 0;}}

extern "C" int a7_gfx_update_caught(struct a7_gfx_context*c,uint32_t r,uint32_t s,uint32_t state){try{return a7_gfx_update(c,r,s,state);}catch(...){c->report.exception=1;c->report.uncertain=1;c->report.status=92;return 0;}}
extern "C" int v7s_create_caught(struct v7s_context*c,const struct a7_gfx_api*a,uint32_t w){try{return v7s_create(c,a,w);}catch(...){c->status=90;return 0;}}
extern "C" int v7s_quick_caught(struct v7s_context*c,unsigned sel){try{return v7s_quick(c,sel);}catch(...){c->status=91;return 0;}}
extern "C" void v7s_destroy_caught(struct v7s_context*c){try{v7s_destroy(c);}catch(...){c->status=92;}}
extern "C" int a7_hud_show_caught(struct a7_hud_context*h,const struct a7_gfx_api*a,uint32_t o,const char*t){try{return a7_hud_show(h,a,o,t);}catch(...){h->exception=1;return 0;}}
extern "C" int a7_hud_hide_caught(struct a7_hud_context*h){try{return a7_hud_hide(h);}catch(...){h->exception=1;return 0;}}
