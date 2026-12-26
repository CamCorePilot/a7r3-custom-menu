/* v7 quick-page renderer: N text labels, three font sizes, white/orange variants.
 * No rectangles yet: selection is shown by orange text. Mirrors the proven label/font
 * construction order from graphics.c (allocate 0x370, ctor, layer, position, size, font, text). */
#include "v7_screen.h"

#define LABEL_BYTES 0x370u
#define FONT_RESOURCE 0x02066003u
#define RAIL_Y0 96.0f
#define RAIL_STEP 48.0f
#define CELL_X0 72.0f
#define CELL_Y0 96.0f
#define CELL_W 144.0f
#define CELL_H 98.0f
#define STRIP_Y 418.0f
#define FOOTER_Y 446.0f

static const uint8_t k_white[4] = {255, 255, 255, 255};  /* font_color reads 4 BYTES (RGBA); floats made the text near-invisible */
static const uint8_t k_orange[4] = {255, 106, 31, 255};
static const uint8_t k_sizes[3] = {16, 20, 24};

static const char *const k_rail[V7S_RAIL_COUNT] = {
    "快捷", "拍摄", "对焦", "连接", "播放", "系统", "原厂"};
static const char *const k_title = "快捷设置";
static const char *const k_counter = "QUICK · 12";
static const char *const k_footer = "方向键 选格    OK 调节    E 编辑    MENU 返回";

/* label slot plan: 0 title, 1 counter, 2..8 rail, 9..20 cell names, 21..32 cell values,
 * 33..35 strip, 36 footer */
#define L_TITLE 0
#define L_COUNTER 1
#define L_RAIL 2
#define L_NAME(q) (9 + (q))
#define L_VAL(q) (21 + (q))
#define L_STRIP(i) (33 + (i))
#define L_FOOTER 36
#define L_TOTAL 37

static int put_text(struct v7s_context *c, unsigned slot, const char *s) {
    unsigned i = 0;
    if (slot >= L_TOTAL || !s) return 0;
    while (s[i] && i < 63) { c->text[slot][i] = s[i]; i++; }
    if (s[i]) return 0;               /* refuse to truncate */
    c->text[slot][i] = 0;
    c->api.label_text(c->labels[slot], c->text[slot]);
    return 1;
}

static int put_font(struct v7s_context *c, unsigned slot, unsigned size_i, int orange) {
    if (slot >= L_TOTAL || size_i > 2) return 0;
    c->api.label_font(c->labels[slot], c->fonts[size_i * 2 + (orange ? 1 : 0)]);
    return 1;
}

static int make_label(struct v7s_context *c, unsigned slot, const uint32_t *layer,
                      float x, float y, float w, float h) {
    void *p;
    if (slot >= V7S_MAX_LABELS) return 0;
    p = c->api.allocate(LABEL_BYTES);
    if (!p) return 0;
    c->labels[slot] = p;
    c->label_live++;
    c->api.label_ctor(p);
    c->api.label_layer(p, layer);
    {
        float pos[2] = {x, y};
        c->api.label_position(p, pos);
        c->api.label_size(p, w, h);
    }
    return put_font(c, slot, V7S_S16, 0);
}

int v7s_create(struct v7s_context *c, const struct a7_gfx_api *api, uint32_t widget) {
    uint32_t layer_id = A7_LAYER_ID;
    unsigned i;
    if (!c || !api) return 0;
    for (i = 0; i < sizeof(*c); i++) ((uint8_t *)c)[i] = 0;
    c->api = *api;
    c->layer_id = A7_LAYER_ID;
    if (!widget) { c->status = 33; return 0; }
    c->pre_layers = 0;
    c->pre_screens = 0;

    /* fonts first: label_font needs valid record ids */
    for (i = 0; i < V7S_FONT_COUNT; i++) {
        unsigned size_i = i / 2;
        int orange = i & 1;
        c->api.font_ctor(c->fontbuf[i]);
        c->api.font_resource(c->fontbuf[i], FONT_RESOURCE);
        c->api.font_size(c->fontbuf[i], k_sizes[size_i]);
        c->api.font_color(c->fontbuf[i], orange ? k_orange : k_white);
        c->api.record_ctor(c->records[i]);
        if (!c->api.font_create((void *)(uintptr_t)c->fontbuf[i][0], c->records[i])) { c->status = 32 + i; return 0; }
        c->fonts[i] = c->api.record_id(c->records[i]);
        if (c->fonts[i] == 0xffffffffu) { c->status = 32 + i; return 0; }
        c->api.font_dtor(c->fontbuf[i]);
    }

    c->layer = c->api.layer_create((void *)(uintptr_t)widget, &layer_id);
    if (!c->layer) { c->status = 40; return 0; }
    c->api.layer_active(c->layer, 0);

    if (!make_label(c, L_TITLE, &layer_id, 72, 8, 240, 34)) { c->status = 41; return 0; }
    if (!put_font(c, L_TITLE, V7S_S24, 0) || !put_text(c, L_TITLE, k_title)) { c->status = 41; return 0; }
    if (!make_label(c, L_COUNTER, &layer_id, 300, 14, 200, 26)) { c->status = 41; return 0; }
    if (!put_text(c, L_COUNTER, k_counter)) { c->status = 41; return 0; }
    for (i = 0; i < V7S_RAIL_COUNT; i++)
        if (!make_label(c, L_RAIL + i, &layer_id, 4, RAIL_Y0 + RAIL_STEP * i, 64, 26)) { c->status = 42; return 0; }
    for (i = 0; i < 12; i++) {
        float x = CELL_X0 + CELL_W * (i % 4), y = CELL_Y0 + CELL_H * (i / 4);
        if (!make_label(c, L_NAME(i), &layer_id, x + 6, y + 6, 132, 24)) { c->status = 43; return 0; }
        if (!make_label(c, L_VAL(i), &layer_id, x + 6, y + 44, 132, 30)) { c->status = 43; return 0; }
        if (!put_font(c, L_VAL(i), V7S_S20, 0)) { c->status = 43; return 0; }
    }
    for (i = 0; i < V7S_STRIP; i++)
        if (!make_label(c, L_STRIP(i), &layer_id, CELL_X0 + 192.0f * i, STRIP_Y, 184, 26)) { c->status = 44; return 0; }
    if (!make_label(c, L_FOOTER, &layer_id, 8, FOOTER_Y, 624, 24)) { c->status = 45; return 0; }
    if (!put_text(c, L_FOOTER, k_footer)) { c->status = 45; return 0; }
    /* Fill every label before the layer first paints; the stock layer
     * renders at creation time, so later label_text alone may never reach
     * the first frame. */
    c->status = 1;
    if (!v7s_quick(c, 0)) { c->status = 46; return 0; }
    c->api.layer_active(c->layer, 1);
    return 1;
}

static void strip_text(struct v7s_context *c, unsigned qi, char out[V7S_STRIP][64]) {
    const struct v7_item *it = &v7_items[v7_quick[qi].idx];
    unsigned v = (unsigned)it->value, n = it->ocount, w, i;
    for (i = 0; i < V7S_STRIP; i++) out[i][0] = 0;
    if (n == 0) {
        const char *s = "打开原厂页",
              *p = s;
        i = 0;
        while (*p && i < 63) out[0][i++] = *p++;
        out[0][i] = 0;
        return;
    }
    w = (n <= V7S_STRIP) ? 0 : (v < 1 ? 0 : (v > n - 2 ? n - V7S_STRIP : v - 1));
    for (i = 0; i < V7S_STRIP && w + i < n; i++) {
        const char *p = v7_options[it->ofirst + w + i];
        unsigned k = 0;
        while (*p && k < 63) out[i][k++] = *p++;
        out[i][k] = 0;
    }
}

int v7s_quick(struct v7s_context *c, unsigned selected) {
    unsigned i;
    char strip[V7S_STRIP][64];
    if (!c || !c->status || selected >= 12) return 0;
    if (!put_text(c, L_TITLE, k_title) || !put_text(c, L_COUNTER, k_counter)) return 0;
    for (i = 0; i < V7S_RAIL_COUNT; i++) {
        if (!put_text(c, L_RAIL + i, k_rail[i])) return 0;
        if (!put_font(c, L_RAIL + i, V7S_S16, i == 0)) return 0;
    }
    for (i = 0; i < V7_QUICK_COUNT; i++) {
        const struct v7_item *it = &v7_items[v7_quick[i].idx];
        const char *val = it->ocount ? v7_options[it->ofirst + it->value] : "›";
        if (!put_text(c, L_NAME(i), it->z)) return 0;
        if (!put_text(c, L_VAL(i), val)) return 0;
        if (!put_font(c, L_VAL(i), V7S_S20, i == selected)) return 0;
    }
    strip_text(c, selected, strip);
    for (i = 0; i < V7S_STRIP; i++) {
        if (!put_text(c, L_STRIP(i), strip[i])) return 0;
        if (!put_font(c, L_STRIP(i), V7S_S16, strip[i][0] != 0 && i == 1)) return 0;
    }
    return put_text(c, L_FOOTER, k_footer);
}

int v7s_destroy(struct v7s_context *c) {
    unsigned i;
    if (!c) return 0;
    if (c->layer) {
        c->api.layer_active(c->layer, 0);
        while (c->label_live) {
            unsigned k = c->label_live - 1;
            c->api.label_dtor(c->labels[k]);
            c->api.release(c->labels[k]);
            c->labels[k] = 0;
            c->label_live--;
        }
        c->api.layer_dtor(c->layer);
        c->api.release(c->layer);
        c->layer = 0;
    }
    for (i = 0; i < V7S_FONT_COUNT; i++) {
        c->api.record_dtor(c->records[i]);
        c->records[i][0] = 0;
        c->records[i][1] = 0;
    }
    c->status = 0;
    return 1;
}

unsigned v7s_label_count(void) { return L_TOTAL; }
