#ifndef A7_LEAN_VIEW_H
#define A7_LEAN_VIEW_H
#include <stdint.h>
#include <stddef.h>
#include "graphics.h"
#include "page_control.h"
/* A source-level native ABI candidate, not a camera command. 27 primary slots
 * from original View address point libObj+0x1205470; opaque base spans 0x28.
 * All vtable storage and instances belong to this provider. */
struct a7_lean_api {
 void *(*sony_ctor)(void *,void *);
 void *(*sony_dtor)(void *);
 void (*release)(void *);
 uint32_t (*event_id)(void *);
 uintptr_t original_view_typeinfo;
};
struct a7_lean_report {uint32_t ctor,entry,exit,main,action,onload,onunload,dtor,deleting,last_event,layout_open,layout_close,layer,owner_tid,closed,entry_tid,dtor_tid,thread_errors;};
struct a7_lean_view {
 uint32_t base[10];
 const struct a7_lean_api *api;
 struct a7_lean_report *report;
 struct a7_gfx_context *graphics;
 struct mp_page *control;uint32_t serial;
 uintptr_t table[29]; /* offset-to-top, RTTI, then exactly 27 entries */
};
int a7_lean_construct(struct a7_lean_view *,const struct a7_lean_api *,struct a7_lean_report *,void *manager);
/* content hooks implemented by product.c (v7 screen) */
int mp_view_content_open(void);
/* flight recorder (product.c): lines go to /tmp/a7r_trace.txt; _f = always logged + fsync */
void mp_trace(const char*tag,uint32_t a,uint32_t b,uint32_t c);
void mp_trace_f(const char*tag,uint32_t a,uint32_t b,uint32_t c);
void mp_trace_q(const char*tag,uint32_t a,uint32_t b,uint32_t c);   /* always logged, no fsync */
void mp_trace_banks(const char*why);
void mp_key_meta(uint32_t id,uint32_t dest,uint32_t cat);   /* dest/category bytes of a real key event */
int mp_v7_key(uint32_t event);   /* 1 = key handled by the v7 page */
void mp_view_content_close(void);
#endif
