#ifndef A7_V7_SCREEN_H
#define A7_V7_SCREEN_H
#include <stdint.h>
#include "graphics.h"
#include "v7_menu_data.h"

#ifdef __cplusplus
extern "C" {
#endif

#define V7S_MAX_LABELS 48
#define V7S_FONT_COUNT 6           /* (16,20,24) x (white,orange) */
#define V7S_RAIL_COUNT 7
#define V7S_QUICK_COLS 4
#define V7S_QUICK_ROWS 3
#define V7S_STRIP 3

struct v7s_context {
    struct a7_gfx_api api;
    void *layer;
    uint32_t layer_id;
    void *labels[V7S_MAX_LABELS];
    uint32_t label_live;
    uint32_t fonts[V7S_FONT_COUNT];   /* font record ids: idx = size_i*2 + orange */
    uint32_t records[V7S_FONT_COUNT][2];
    uint32_t fontbuf[V7S_FONT_COUNT][18];
    char text[V7S_MAX_LABELS][64];
    uint32_t pre_layers, pre_screens;
    uint32_t status;
};

enum { V7S_WHITE = 0, V7S_ORANGE = 1 };
enum { V7S_S16 = 0, V7S_S20 = 1, V7S_S24 = 2 };

/* lifecycle: create the layer, the six fonts and all labels for the quick page */
int v7s_create(struct v7s_context *c, const struct a7_gfx_api *api, uint32_t widget);
int v7s_destroy(struct v7s_context *c);

/* quick page: selected cell 0..11; returns 0 when the page is not constructed */
int v7s_quick(struct v7s_context *c, unsigned selected);

/* helpers */
int v7s_set(struct v7s_context *c, unsigned slot, const char *utf8);
unsigned v7s_label_count(void);

/* exception-guarded wrappers (graphics_catch.cpp) */
int v7s_create_caught(struct v7s_context *c, const struct a7_gfx_api *api, uint32_t widget);
int v7s_quick_caught(struct v7s_context *c, unsigned selected);
void v7s_destroy_caught(struct v7s_context *c);

#ifdef __cplusplus
}
#endif
#endif
