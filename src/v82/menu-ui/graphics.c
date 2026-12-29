/* v7 page renderer, round 2 "D": tab bar on top, a dark card behind every row / quick cell (the selected one orange), no title row.
 * Only label primitives the emulator has shown (dumps/emu/glyphs.md): block glyph cards in slot order below the text, text 22..34 px.
 * create/observe/destroy are the shipped code. */
#include "graphics.h"
#include "quick_edit.h"
#include "option_pick.h"
#include "v7_menu_data.h"

#define LABEL_BYTES 0x370u
#define FONT_RESOURCE 0x02066003u

/* slot plan (labels draw in slot order, a higher slot on top): 0..3 full-screen scrim bands, 4..12 cards, 13 tab underline, 14..20 tabs, 21..29 names, 30..38 values, 39..41 strip, 42 hint, 43 position */
#define L_SCRIM(i) (i)
#define L_CARD(i) (4 + (i))
#define L_ULINE 13
#define L_TAB 14
#define L_NAME(q) (21 + (q))
#define L_VAL(q) (30 + (q))
#define L_STRIP(i) (39 + (i))
#define L_HINT 42
#define L_POS 43
#define L_TITLE L_TAB   /* the create code starts this label on F24W, the rest on F16W; the first update sets the real fonts */

static const uint8_t k_white[4]  = {255, 255, 255, 255}; /* 第一层级：亮白主角（参数值、列表主字、选中态名） */
static const uint8_t k_silver[4] = {187, 187, 204, 255}; /* 第二层级：冷银灰（未选卡片名、未选页签、辅助说明） */
static const uint8_t k_orange[4] = {255, 119,  34, 255}; /* 第三层级：通透琥珀橙焦点文字与下划线 */
static const uint8_t k_band[4]   = {221,  85,  17, 238}; /* 选中卡片底：温润饱满琥珀橙（~93% 不透明） */
static const uint8_t k_card[4]   = { 34,  34,  51, 221}; /* 未选中卡片底：~87% 暗熏炭灰玻璃，融入磨砂底幕 */
static const uint8_t k_scrim[4]  = { 17,  17,  17, 187}; /* 中景主舞台：~73% 暗熏磨砂半透明 */
static const uint8_t k_bar[4]    = { 17,  17,  17, 221}; /* 顶/底三段式锚定暗带：~87% 沉稳暗室边框 */
struct a7_font_spec { uint8_t size; const uint8_t *rgba; };
static const struct a7_font_spec k_fonts[] = {
    {26, k_silver}, {26, k_orange}, {30, k_white}, {24, k_silver}, {34, k_white}, {22, k_silver},
    {44, k_card}, {44, k_band}, {100, k_card}, {100, k_band}, {44, k_orange},
    {168, k_scrim}, {84, k_bar}, {24, k_white},
};
#define F_SIDE_W 0u       /* tabs, strip neighbours (silver) */
#define F_SIDE_O 1u       /* active tab, current strip entry (amber orange) */
#define F_LIST 2u         /* list names and values (pure white) */
#define F_QNAME 3u        /* unselected quick card name (silver) */
#define F_QVAL 4u         /* quick card value (pure white hero) */
#define F_HINT 5u         /* hint and position (silver) */
#define F_RCARD 6u        /* list row card, normal / selected */
#define F_RCARD_SEL 7u
#define F_CCARD 8u        /* quick cell card, normal / selected */
#define F_CCARD_SEL 9u
#define F_ULINE 10u       /* underline of the active tab */
#define F_SCRIM 11u       /* middle stage 75% frosted scrim (2 x 168 px: y=64..397) */
#define F_SCRIM_BAR 12u   /* top & bottom 87% anchor bars (84 px: y=0..63 & y=398..479) */
#define F_QNAME_SEL 13u   /* selected quick card name & compact white value (24 px pure white) */
#define F24W F_QNAME_SEL
#define F16W F_HINT
#define F_COUNT (sizeof k_fonts / sizeof k_fonts[0])
_Static_assert(sizeof k_fonts / sizeof k_fonts[0] <= A7_GFX_FONTS, "font records fit the context arrays");

#define SIDE_PX 26
#define TAB_X0 A7_TAB_X0
#define TAB_W A7_TAB_W
#define TAB_Y 22          /* 上提 4 px 给下划线与第 1 行橙卡留出 5 px 呼吸间隙，仍避开 y<32 硬件死区 */
#define TAB_H 34
#define ULINE_TEXT "▁▁"   /* 2 x 44 px, the underline is the bottom eighth: 5.5 px */
#define ULINE_Y 13
#define ULINE_W 120
#define ULINE_H 52
#define STRIP_X A7_STRIP_X
#define STRIP_W A7_STRIP_W
#define STRIP_Y A7_STRIP_Y
#define STRIP_H A7_STRIP_H
#define HINT_Y 442
#define HINT_H 30
#define HINT_PX 22
#define HINT_X 14
#define HINT_W 510   /* descriptions are at most 20 full-width characters (440 px) + padding; aligns cleanly with POS_R */
#define POS_R 626    /* 与右侧卡片边缘 x=628 对齐，实现瑞士网格左右对称 */
/* list: 7 rows of 48 px, cards 616 x 44 */
#define ROW0 A7_ROW0
#define LROWS A7_LIST_ROWS
#define LPITCH A7_LIST_PITCH
#define LPX 30
#define LTH 40
#define LNAME_X 28
#define LVAL_X 380         /* values are right aligned in [380, 618) */
#define LVAL_R 618
#define NAME_GAP 4         /* the engine keeps about 0.6 em free behind a text inside its box: that is the visible gap */
#define RCARD_TEXT "██████████████"   /* 14 x 44 px = 616 */
#define RCARD_X 12
#define RCARD_DY (-2)      /* box y relative to the row top: ink (44 px) centred in the 48 px pitch */
#define RCARD_W 650
#define RCARD_H 54
/* quick page: 3 x 3 cards of 200 x 100 px, 8 px apart */
#define QCOLS A7_QUICK_COLS
#define QN V7_QUICK_COUNT
_Static_assert(PK_ROWS == A7_LIST_ROWS, "the option picker pages are as long as the list pages");
#define QX0 A7_QUICK_X0
#define QY0 A7_ROW0
#define QPITCH_X A7_QUICK_PITCH_X
#define QPITCH_Y A7_QUICK_PITCH_Y
_Static_assert(V7_QUICK_COUNT == 9, "the quick page has 9 name / value / card label slots");
#define QPAD 16
#define QNAME_Y 15   /* 下沉 3 px 让卡片内视觉重心沉稳居中 */
#define QNAME_H 32
#define QVAL_Y 50
#define QVAL_H 46
#define CCARD_TEXT "██"
#define CCARD_DY (-4)
#define CCARD_W 300      /* 200 px of glyphs + about 0.6 em of padding (62 px at 100 px): 260 ended in an ellipsis */
#define CCARD_H 110

/* tab names: quick, the categories in the order of the exported data (v7_cats), the original menu; tab 6 is the original menu */
_Static_assert(V7_CAT_COUNT == 5, "tabs 1..5 are the categories, tab 6 the original menu");
static const char *tab_name(unsigned i) { return i == 0 ? "快捷" : (i > V7_CAT_COUNT ? "原厂" : v7_cats[i - 1u].z); }
static const char *const k_desc_stock = "打开相机原厂的完整菜单";   /* hint row of the original-menu tab */
#define QITEM(q) (a7_quick_idx[q])   /* the item in quick cell q (runtime table, editable: quick_edit.c) */
uint32_t a7_last_key;
uint32_t a7_rail, a7_group, a7_top;
static unsigned g_mode;   /* 0 quick grid positions, 1 list positions */

static void copy_text(char *dst, const char *src) {
    unsigned i = 0;
    while (src[i] && i < 63) { dst[i] = src[i]; i++; }
    dst[i] = 0;
}

_Static_assert(V7_ITEM_COUNT == 213, "a7_v7_value size follows the generated item table");
int16_t a7_v7_value[V7_ITEM_COUNT];
const char *a7_hint_text, *a7_strip_text;
uint8_t a7_qe_mode;
void a7_v7_values_reset(void) { qe_defaults(); pk_close(); a7_hint_text = a7_strip_text = 0; a7_qe_mode = 0; for (unsigned i = 0; i < V7_ITEM_COUNT; i++) a7_v7_value[i] = v7_items[i].value; a7_last_key = 0; a7_rail = a7_group = a7_top = 0; g_mode = 0; }
/* strip: the three options around the current value (mirrors v7_screen.c) */
static void strip_text(unsigned qi, char out[3][64]) {
    const struct v7_item *it = &v7_items[QITEM(qi)];
    unsigned v = (unsigned)a7_v7_value[QITEM(qi)], n = it->ocount, w, i;
    for (i = 0; i < 3; i++) out[i][0] = 0;
    if (n == 0) { copy_text(out[0], "打开原厂页"); return; }
    if (v >= n) v = 0;
    w = (n <= 3) ? 0 : (v < 1 ? 0 : (v > n - 3 ? n - 3 : v - 1));
    for (i = 0; i < 3 && w + i < n; i++) copy_text(out[i], v7_options[it->ofirst + w + i]);
}

#if defined(__arm__)
static uint32_t tid(void){register uint32_t r0 __asm__("r0");register uint32_t r7 __asm__("r7")=224;__asm__ volatile("svc 0":"=r"(r0):"r"(r7):"memory","cc");return r0;}
#else
static uint32_t tid(void){return 1;}   /* desktop preview (tools/preview): there is no camera thread */
#endif
extern void mp_trace_f(const char *, uint32_t, uint32_t, uint32_t);   /* flight recorder in product.c */
static void gdump(const char *tag, const struct a7_gfx_snapshot *s) {
    unsigned i;
    mp_trace_f(tag, (s->layers << 16) | s->screens, s->status, s->reads);
    for (i = 0; i < s->layers && i < 12; i++) mp_trace_f("gL", i, s->layer[i].id, s->layer[i].object);
    for (i = 0; i < s->screens && i < 12; i++) mp_trace_f("gS", i, s->screen[i].id, s->screen[i].object);
}
static int same_entries(const struct a7_gfx_snapshot*a,const struct a7_gfx_snapshot*b){
 if(!a||!b||a->layers!=b->layers||a->screens!=b->screens)return 0;
 for(unsigned i=0;i<a->layers;i++)if(a->layer[i].id!=b->layer[i].id||a->layer[i].object!=b->layer[i].object)return 0;
 for(unsigned i=0;i<a->screens;i++)if(a->screen[i].id!=b->screen[i].id||a->screen[i].object!=b->screen[i].object)return 0;
 return 1;
}
static int absent(const struct a7_gfx_snapshot*s){for(unsigned i=0;i<s->layers;i++)if(s->layer[i].id==A7_LAYER_ID)return 0;for(unsigned i=0;i<s->screens;i++)if(s->screen[i].id==A7_LAYER_ID)return 0;return 1;}
static int ids(const struct a7_gfx_api*a){uint32_t d,h,i;
 return a->reader(a->reader_context,a->default_id,&d,4)&&a->reader(a->reader_context,a->hidden_id,&h,4)&&a->reader(a->reader_context,a->invisible_id,&i,4)&&d&&h&&i&&A7_LAYER_ID!=d&&A7_LAYER_ID!=h&&A7_LAYER_ID!=i;}
static int reserved_layers(const struct a7_gfx_api*a,const struct a7_gfx_snapshot*s){uint32_t d,h;unsigned dc=0,hc=0;
 if(!a->reader(a->reader_context,a->default_id,&d,4)||!a->reader(a->reader_context,a->hidden_id,&h,4))return 0;
 for(unsigned j=0;j<s->layers;j++){dc+=s->layer[j].id==d;hc+=s->layer[j].id==h;}return dc==1&&hc==1;}
int a7_gfx_prepare(struct a7_gfx_context*c,const struct a7_gfx_api*a,uint32_t owner){
 if(!c||!a||!owner)return 0;for(unsigned i=0;i<sizeof(*c);i++)((uint8_t*)c)[i]=0;c->api=*a;c->report.version=1;c->report.owner_tid=owner;c->report.font_id=0xffffffffu;
 if(tid()!=owner){c->report.thread_errors++;c->report.status=20;return 0;}
 if(!ids(a)||!a7_gfx_snapshot(a,&c->before)||!absent(&c->before)||!reserved_layers(a,&c->before)){c->report.status=c->before.status?100+c->before.status:21;c->report.reads=c->before.reads;c->report.bytes=c->before.bytes;return 0;}
 c->report.pre_valid=1;c->report.before_layers=c->before.layers;c->report.before_screens=c->before.screens;return 1;
}

/* name / value label geometry: quick card (mode 0, name above value) or list row (mode 1, name left, value area right) */
static void name_val_geom(unsigned mode, unsigned q, float n[4], float v[4]) {
    if (mode == 0) {
        float cx = QX0 + (float)QPITCH_X * (float)(q % QCOLS), cy = QY0 + (float)QPITCH_Y * (float)(q / QCOLS);
        n[0] = cx + QPAD; n[1] = cy + QNAME_Y; n[2] = 200 - QPAD - 8; n[3] = QNAME_H;
        v[0] = cx + QPAD; v[1] = cy + QVAL_Y; v[2] = 200 - QPAD - 8; v[3] = QVAL_H;
    } else if (q < LROWS) {
        float y = ROW0 + (float)LPITCH * (float)q + (float)(LPITCH - LTH) / 2.0f;
        n[0] = LNAME_X; n[1] = y; n[2] = LVAL_X - NAME_GAP - LNAME_X; n[3] = LTH;
        v[0] = LVAL_X; v[1] = y; v[2] = LVAL_R - LVAL_X; v[3] = LTH;
    } else {
        n[0] = v[0] = -2000; n[1] = v[1] = -2000; n[2] = v[2] = 8; n[3] = v[3] = 8;
    }
}
/* initial geometry of every label slot; tools/preview reuses it so the desktop picture cannot drift from the camera */
static void label_geom(unsigned k, float pos[2], float *pw, float *ph) {
    float w, h, n[4], v[4];
    if (k >= L_TAB && k < L_TAB + 7) { pos[0] = TAB_X0 + (float)TAB_W * (float)(k - L_TAB); pos[1] = TAB_Y; w = TAB_W; h = TAB_H; }
    else if (k >= L_NAME(0) && k <= L_NAME(QN - 1)) { name_val_geom(0, k - L_NAME(0), n, v); pos[0] = n[0]; pos[1] = n[1]; w = n[2]; h = n[3]; }
    else if (k >= L_VAL(0) && k <= L_VAL(QN - 1)) { name_val_geom(0, k - L_VAL(0), n, v); pos[0] = v[0]; pos[1] = v[1]; w = v[2]; h = v[3]; }
    else if (k >= L_STRIP(0) && k < L_STRIP(0) + 3) { pos[0] = STRIP_X + (float)STRIP_W * (float)(k - L_STRIP(0)); pos[1] = STRIP_Y; w = STRIP_W; h = STRIP_H; }
    else if (k == L_HINT) { pos[0] = 8; pos[1] = HINT_Y; w = 624; h = HINT_H; }
    else if (k == L_POS) { pos[0] = POS_R - 200; pos[1] = HINT_Y; w = 200; h = HINT_H; }
    else { pos[0] = -2000; pos[1] = -2000; w = 260; h = 110; }   /* cards and the underline start parked */
    *pw = w; *ph = h;
}

/* geometry & font cache: setters run only when a value changes (they flag the label dirty every time) */
static float g_geo[A7_GFX_LABELS][4];
static uint32_t g_font[A7_GFX_LABELS];
static void geo_reset(void) {
    for (unsigned k = 0; k < A7_GFX_LABELS; k++) {
        float p[2];
        label_geom(k, p, &g_geo[k][2], &g_geo[k][3]);
        g_geo[k][0] = p[0]; g_geo[k][1] = p[1];
        g_font[k] = 0xffffffffu;
    }
}
static void place(struct a7_gfx_context *c, unsigned k, float x, float y, float w, float h) {
    float *g = g_geo[k], p[2];
    if (g[0] != x || g[1] != y) { p[0] = x; p[1] = y; c->api.label_position(c->labels[k], p); g[0] = x; g[1] = y; }
    if (g[2] != w || g[3] != h) { c->api.label_size(c->labels[k], w, h); g[2] = w; g[3] = h; }
}
/* one-off label style at creation, shared with tools/preview/harness.c: text wider than the label ends in an ellipsis instead of being cut
 * (GEN_Label::setTruncation; emulator-verified with plain fonts and later label_font swaps). setHorizontalAlign is NOT used: on the camera font
 * it freezes the label's text (emulator, dumps/emu/shots/aligntest), so alignment is done by put_text() below. */
static void label_style(const struct a7_gfx_api *a, void *p) {
    if (a->label_trunc) a->label_trunc(p, 1);
}

int a7_gfx_create(struct a7_gfx_context *c) {
    const struct a7_gfx_api *a = &c->api;
    struct a7_gfx_report *r = &c->report;
    uint32_t layer_id = A7_LAYER_ID;
    unsigned i, k;
    r->create_tid = tid();
    if (r->create_tid != r->owner_tid) { r->thread_errors++; r->status = 20; return 0; }
    if (!r->pre_valid || r->stage || !ids(a) || !a7_gfx_snapshot(a, &c->work) ||
        !absent(&c->work) || !reserved_layers(a, &c->work)) { r->status = 22; return 0; }
    c->before = c->work;
    r->before_layers = c->before.layers;
    r->before_screens = c->before.screens;

    /* 1) every label first (proven order) */
    for (i = 0; i < A7_GFX_LABELS; i++) {
        c->labels[i] = a->allocate(LABEL_BYTES);
        if (!c->labels[i]) { r->status = 23; return 0; }
    }
    c->label = c->labels[0];
    r->label = (uint32_t)(uintptr_t)c->label;
    r->stage = 1;

    /* 2) font records, one per k_fonts[] entry */
    for (i = 0; i < F_COUNT; i++) {
        a->record_ctor(c->records[i]);
        a->font_ctor(c->fontbuf[i]);
        a->font_resource(c->fontbuf[i], FONT_RESOURCE);
        a->font_size(c->fontbuf[i], k_fonts[i].size);
        a->font_color(c->fontbuf[i], k_fonts[i].rgba);
        if (!a->font_create((void *)(uintptr_t)c->fontbuf[i][0], c->records[i]) ||
            (c->font_ids[i] = a->record_id(c->records[i])) == 0xffffffffu) { r->status = 24; return 0; }
        a->font_dtor(c->fontbuf[i]);
    }
    r->font_id = c->font_ids[0];
    r->stage = 2;

    /* 3) the layer */
    c->layer = a->layer_create((void *)(uintptr_t)c->before.widget, &layer_id);
    if (!c->layer) { r->status = 25; return 0; }
    c->layer_live = 1;
    r->layer = (uint32_t)(uintptr_t)c->layer;
    r->stage = 3;
    a->layer_active(c->layer, 0);
    r->screen = ((uint32_t *)c->layer)[13];
    if (!r->screen || ((uint32_t *)c->layer)[1] != layer_id) { r->status = 26; r->uncertain = 1; return 0; }

    /* 4) labels: ctor, layer, geometry, font, style, text */
    geo_reset();
    for (k = 0; k < A7_GFX_LABELS; k++) {
        float pos[2];
        float w, h;
        void *p = c->labels[k];
        label_geom(k, pos, &w, &h);
        a->label_ctor(p);
        c->label_live++;
        r->stage = 4;
        a->label_layer(p, &layer_id);
        a->label_position(p, pos);
        a->label_size(p, w, h);
        uint32_t init_fid = c->font_ids[(k == L_TITLE) ? F24W : F16W];
        a->label_font(p, init_fid);
        g_font[k] = init_fid;
        label_style(a, p);
        c->text[k][0] = 0;
        a->label_text(p, c->text[k]);
    }
    r->stage = 5;
    r->constructed = 1;
    (void)a7_gfx_update(c, 0, 0, 0);   /* first-frame text before the layer goes live, as the proven page did */
    a->layer_active(c->layer, 1);
    r->active = 1;
    r->stage = 6;
    if (a7_gfx_snapshot(a, &c->work)) gdump("gcre", &c->work);
    return 1;
}

void a7_gfx_observe(struct a7_gfx_context *c) {
    struct a7_gfx_report *r = &c->report;
    if (tid() != r->owner_tid) { r->thread_errors++; r->status = 20; return; }
    r->dirty = 0;
    for (unsigned i = 0; i < c->label_live; i++) r->dirty |= ((uint8_t *)c->labels[i])[0x2d5];
    int ok = a7_gfx_snapshot(&c->api, &c->work);
    r->reads = c->work.reads;
    r->bytes = c->work.bytes;
    if (!ok) { r->status = 27; return; }
    unsigned layers = 0, screens = 0;
    for (unsigned i = 0; i < c->work.layers; i++)
        if (c->work.layer[i].id == A7_LAYER_ID && c->work.layer[i].object == r->layer) layers++;
    for (unsigned i = 0; i < c->work.screens; i++)
        if (c->work.screen[i].id == A7_LAYER_ID && c->work.screen[i].object == r->screen) screens++;
    r->post_valid = layers == 1 && screens == 1 && reserved_layers(&c->api, &c->work);
    if (!r->post_valid) { mp_trace_f("gobs", layers | (screens << 8), r->layer, r->screen); gdump("gobsw", &c->work); }   /* informational only */
}

int a7_gfx_destroy(struct a7_gfx_context *c) {
    const struct a7_gfx_api *a = &c->api;
    struct a7_gfx_report *r = &c->report;
    unsigned i;
    r->destroy_tid = tid();
    if (r->destroy_tid != r->owner_tid) { r->thread_errors++; r->status = 20; r->uncertain = 1; return 0; }
    if (c->layer_live) { a->layer_active(c->layer, 0); r->active = 0; }   /* hide first: never leave a watermark behind, whatever follows */
    if (r->uncertain) return 0;
    if (!a7_gfx_snapshot(a, &c->pre_destroy)) { r->status = 29; r->uncertain = 1; return 0; }
    gdump("gdpre", &c->pre_destroy);
    if (c->layer_live) {
        /* Compare against the stock state with only this page's exact Layer/Screen removed (as the proven page did).
         * Without this, restored is always false and every destroy poisons the context (uncertain -> no second page). */
        struct a7_gfx_snapshot *q = &c->pre_destroy;
        unsigned ownl = 0, owns = 0, n, m;
        for (n = 0; n < q->layers; n++) if (q->layer[n].id == A7_LAYER_ID) { if (q->layer[n].object != r->layer) { r->uncertain = 1; r->status = 32; return 0; } ownl++; }
        for (n = 0; n < q->screens; n++) if (q->screen[n].id == A7_LAYER_ID) { if (q->screen[n].object != r->screen) { r->uncertain = 1; r->status = 32; return 0; } owns++; }
        if (ownl < 1) { mp_trace_f("gdmis", ownl | (owns << 8), r->layer, r->screen); r->uncertain = 1; r->status = 32; return 0; }
        if (ownl != 1 || owns != 1) mp_trace_f("gdodd", ownl | (owns << 8), r->layer, r->screen);   /* odd, but our layer is listed: go on */
        for (n = 0; n < q->layers;) { if (q->layer[n].id == A7_LAYER_ID) { for (m = n + 1; m < q->layers; m++) q->layer[m - 1] = q->layer[m]; q->layers--; } else n++; }
        for (n = 0; n < q->screens;) { if (q->screen[n].id == A7_LAYER_ID) { for (m = n + 1; m < q->screens; m++) q->screen[m - 1] = q->screen[m]; q->screens--; } else n++; }
    }
    while (c->label_live) {
        unsigned j = c->label_live - 1;
        a->label_dtor(c->labels[j]);
        c->label_live--;
    }
    for (i = 0; i < A7_GFX_LABELS; i++) if (c->labels[i]) { a->release(c->labels[i]); c->labels[i] = 0; }
    c->label = 0;
    for (i = 0; i < F_COUNT; i++) { a->record_dtor(c->records[i]); c->records[i][0] = 0; c->records[i][1] = 0; c->font_ids[i] = 0; }
    if (c->layer_live) { a->layer_dtor(c->layer); c->layer_live = 0; a->release(c->layer); c->layer = 0; }
    if (!a7_gfx_snapshot(a, &c->work)) { r->status = 29; r->uncertain = 1; return 0; }
    r->after_layers = c->work.layers;
    r->after_screens = c->work.screens;
    gdump("gdpost", &c->work);
    r->restored = absent(&c->work) && same_entries(&c->pre_destroy, &c->work);
    r->destructed = 1;
    r->stage = 7;
    if (!absent(&c->work)) { r->status = 30; r->uncertain = 1; }   /* our Layer/Screen is still registered: unsafe to build another page */
    else if (!r->restored) mp_trace_f("gddiff", 0, 0, 0);          /* other entries changed meanwhile (framework activity); ours are gone: fine */
    return !r->uncertain;
}

static int set_text(struct a7_gfx_context *c, unsigned label, const char *t) {
    unsigned i = 0;
    int changed = 0;
    if (label >= A7_GFX_LABELS) return 0;
    while (i < 63 && t[i]) i++;
    if (t[i]) { while (i > 0 && ((unsigned char)t[i] & 0xC0u) == 0x80u) i--; }   /* too long: clip at a character boundary; failing here used to abort the whole redraw */
    for (unsigned j = 0; j < i; j++) if (c->text[label][j] != t[j]) changed = 1;
    if (c->text[label][i]) changed = 1;
    if (!changed) return 1;
    for (unsigned j = 0; j < i; j++) c->text[label][j] = t[j];
    c->text[label][i] = 0;
    c->api.label_text(c->labels[label], c->text[label]);
    return 1;
}

static void put_uint(char *dst, unsigned *o, unsigned v) {
    char t[10]; int n = 0;
    do { t[n++] = (char)('0' + v % 10u); v /= 10u; } while (v && n < 10);
    while (n) dst[(*o)++] = t[--n];
}
/* width of a text on the camera font (measured in the emulator, dumps/emu/glyphs.md): ASCII half an em, the space only 0.3 em, two-byte characters
 * (Latin-1 / Greek / Cyrillic, "·") half an em except "±" (one em), everything else (CJK, full-width forms, arrows, blocks) one em.
 * The engine ellipsises text that does not fit with half an em to spare. */
static float text_w(const char *s, unsigned px) {
    float w = 0;
    unsigned i;
    for (i = 0; s[i]; i++) {
        unsigned char ch = (unsigned char)s[i];
        if ((ch & 0xC0u) == 0x80u) continue;   /* continuation byte */
        if (ch == ' ') w += 0.3f * (float)px;
        else if (ch < 0x80u) w += 0.5f * (float)px;
        else if (ch < 0xE0u) w += ((ch == 0xC2u && (unsigned char)s[i + 1] == 0xB1u) ? 1.0f : 0.5f) * (float)px;
        else w += (float)px;
    }
    return w;
}
#define QTEXT_W (200 - QPAD - 8)   /* inner width of a quick card's name / value label */
static int fits_card(const char *t, unsigned px) { return text_w(t, px) + 0.6f * (float)px + 2.0f <= (float)QTEXT_W; }   /* the engine keeps about 0.6 em + 2 px free behind a text */
enum { AL_L, AL_C, AL_R };
/* put the (already set) text of label k left / centred / right in the area [ax, ax+aw). The label box runs from the text start to 16 px past the area, not
 * to the estimated text end: the engine ellipsises text that does not fit its box with some padding to spare (emulator: 4 CJK chars = 80 px did not fit an 84 px box).
 * Text that nearly fills the area keeps the whole area, so the label's own ellipsis cuts it. */
static void put_text(struct a7_gfx_context *c, unsigned k, float ax, float ay, float aw, float ah, unsigned px, int mode) {
    float tw = text_w(c->text[k], px), x, w;
    if (mode == AL_L || tw + (float)px >= aw) { place(c, k, ax, ay, aw, ah); return; }
    x = ax + (mode == AL_R ? aw - tw : (aw - tw) / 2.0f);
    w = ax + aw + (float)px - x;
    if (x + w > 640.0f) w = 640.0f - x;
    place(c, k, x, ay, w, ah);
}
static int set_font_text(struct a7_gfx_context *c, unsigned k, const char *t, unsigned font) {
    if (!set_text(c, k, t)) return 0;
    uint32_t fid = c->font_ids[font];
    if (g_font[k] != fid) { c->api.label_font(c->labels[k], fid); g_font[k] = fid; }
    return 1;
}
static void join3(char *dst, const char *a, const char *b, const char *c) {   /* a + b + c, clipped at 63 bytes */
    unsigned o = 0, i;
    for (i = 0; a[i] && o < 63; i++) dst[o++] = a[i];
    for (i = 0; b[i] && o < 63; i++) dst[o++] = b[i];
    for (i = 0; c[i] && o < 63; i++) dst[o++] = c[i];
    dst[o] = 0;
}
/* a dark card behind each of the first n rows (mode 1) or cells (mode 0), the selected one orange; the rest is parked */
static int show_cards(struct a7_gfx_context *c, unsigned mode, unsigned n, int sel) {
    unsigned i;
    for (i = 0; i < QN; i++) {
        unsigned f = mode == 0 ? ((int)i == sel ? F_CCARD_SEL : F_CCARD) : ((int)i == sel ? F_RCARD_SEL : F_RCARD);
        if (!set_font_text(c, L_CARD(i), mode == 0 ? CCARD_TEXT : RCARD_TEXT, f)) return 0;
        if (i >= n) place(c, L_CARD(i), -2000, -2000, mode == 0 ? CCARD_W : RCARD_W, mode == 0 ? CCARD_H : RCARD_H);
        else if (mode == 0) place(c, L_CARD(i), QX0 + (float)QPITCH_X * (float)(i % QCOLS), QY0 + (float)QPITCH_Y * (float)(i / QCOLS) + CCARD_DY, CCARD_W, CCARD_H);
        else place(c, L_CARD(i), RCARD_X, ROW0 + (float)LPITCH * (float)i + RCARD_DY, RCARD_W, RCARD_H);
    }
    return 1;
}
/* tab bar: 7 tabs, the active one orange with a 6 px underline; in quick-edit mode tab 0 turns into orange "取消" */
static int draw_tabs(struct a7_gfx_context *c, unsigned active) {
    unsigned i;
    for (i = 0; i < 7; i++) {
        const char *label = (a7_qe_mode && i == 0) ? "取消" : tab_name(i);
        unsigned font = (i == active || (a7_qe_mode && i == 0)) ? F_SIDE_O : F_SIDE_W;
        if (!set_font_text(c, L_TAB + i, label, font)) return 0;
        put_text(c, L_TAB + i, TAB_X0 + (float)TAB_W * (float)i, TAB_Y, TAB_W, TAB_H, SIDE_PX, AL_C);
    }
    if (!set_font_text(c, L_ULINE, ULINE_TEXT, F_ULINE)) return 0;
    place(c, L_ULINE, TAB_X0 + (float)TAB_W * (float)active + 1.5f, ULINE_Y, ULINE_W, ULINE_H);
    return 1;
}
/* "▲ 4/10 ▼" at the right end of the hint row: position of the selected row, arrows only where the list continues; total 0 hides it */
static int show_pos(struct a7_gfx_context *c, unsigned cur, unsigned total, int up, int down) {
    char b[48];
    unsigned o = 0, i;
    static const char UP[] = "▲", DN[] = "▼";
    if (total) {
        if (up) { for (i = 0; UP[i]; i++) b[o++] = UP[i]; } else { b[o++] = ' '; b[o++] = ' '; }
        b[o++] = ' ';
        put_uint(b, &o, cur); b[o++] = '/'; put_uint(b, &o, total);
        b[o++] = ' ';
        if (down) { for (i = 0; DN[i]; i++) b[o++] = DN[i]; } else { b[o++] = ' '; b[o++] = ' '; }
    }
    b[o] = 0;
    if (!set_font_text(c, L_POS, b, F_HINT)) return 0;
    put_text(c, L_POS, POS_R - 200, HINT_Y, 200, HINT_H, HINT_PX, AL_R);
    return 1;
}
/* 三段式画幅底幕（仍只占 4 个 label，零额外开销）：
 *   slot 0: 顶栏暗室框 (84px, ~87% 不透明, 覆盖 y=0..63)
 *   slot 1/2: 主舞台 75% 磨砂透光 (2 x 168px, 覆盖 y=64..397，唯一中缝 y=231 藏在卡片背后)
 *   slot 3: 底栏暗室框 (84px, ~87% 不透明, 覆盖 y=398..479，稳稳托住底部组条与提示行) */
#define SCRIM_BAR_TEXT "████████"  /* 8 x 84 px = 672 > 640 */
#define SCRIM_MID_TEXT "████"      /* 4 x 168 px = 672 > 640 */
static int show_shades(struct a7_gfx_context *c) {
    if (!set_font_text(c, L_SCRIM(0), SCRIM_BAR_TEXT, F_SCRIM_BAR)) return 0;
    place(c, L_SCRIM(0), 0, -25.0f, 760.0f, 96.0f);   /* 精准收尾于 y=63，与中景 y=64 零重叠 */
    if (!set_font_text(c, L_SCRIM(1), SCRIM_MID_TEXT, F_SCRIM)) return 0;
    place(c, L_SCRIM(1), 0, 57.0f, 780.0f, 184.0f);   /* y=64..231 */
    if (!set_font_text(c, L_SCRIM(2), SCRIM_MID_TEXT, F_SCRIM)) return 0;
    place(c, L_SCRIM(2), 0, 224.0f, 780.0f, 184.0f);  /* y=232..398 */
    if (!set_font_text(c, L_SCRIM(3), SCRIM_BAR_TEXT, F_SCRIM_BAR)) return 0;
    place(c, L_SCRIM(3), 0, 392.0f, 760.0f, 96.0f);   /* 精准起于 y=398，与中景零缝隙 */
    return 1;
}
/* strip and hint are the same on both pages; the strip is centred per label, the hint row holds the description of the selected item */
static int draw_frame(struct a7_gfx_context *c, unsigned active_tab, const char *hint, const char *strip[3], int strip_cur) {
    unsigned i;
    if (!show_shades(c) || !draw_tabs(c, active_tab)) return 0;
    for (i = 0; i < 3; i++) {
        if (!set_font_text(c, L_STRIP(i), strip[i], (strip[i][0] && (int)i == strip_cur) ? F_SIDE_O : F_SIDE_W)) return 0;
        put_text(c, L_STRIP(i), STRIP_X + (float)STRIP_W * (float)i, STRIP_Y, STRIP_W, STRIP_H, SIDE_PX, AL_C);
    }
    if (!set_font_text(c, L_HINT, hint, F_HINT)) return 0;
    put_text(c, L_HINT, HINT_X, HINT_Y, HINT_W, HINT_H, HINT_PX, AL_L);
    return 1;
}
/* quick cells (mode 0) or list rows (mode 1): the name/value labels are moved, nothing is created or destroyed */
static void place_labels(struct a7_gfx_context *c, unsigned mode) {
    unsigned q;
    if (g_mode == mode) return;
    for (q = 0; q < QN; q++) {
        float n[4], v[4];
        name_val_geom(mode, q, n, v);
        place(c, L_NAME(q), n[0], n[1], n[2], n[3]);
        place(c, L_VAL(q), v[0], v[1], v[2], v[3]);
    }
    g_mode = mode;
}
static int update_list(struct a7_gfx_context *c, uint32_t row) {
    unsigned r, g = 0, total = 0, shown = 0;
    const struct v7_cat *ct = 0;
    const struct v7_group *gr = 0;
    static char sb[3][64];
    const char *strip[3] = {"", "", ""};
    place_labels(c, 1);
    if (a7_rail >= 1u && a7_rail <= V7_CAT_COUNT) {
        ct = &v7_cats[a7_rail - 1u];
        g = a7_group % ct->gcount;
        gr = &v7_groups[ct->gfirst + g];
        total = gr->icount;
    }
    for (r = 0; r < QN; r++) {
        const struct v7_item *it = (gr && r < LROWS && a7_top + r < total) ? &v7_items[gr->ifirst + a7_top + r] : 0;
        if (it) {
            unsigned v = (unsigned)a7_v7_value[gr->ifirst + a7_top + r];
            int na = it->ocount && v >= it->ocount;   /* raw value not in the option table: unavailable in this state */
            float y = ROW0 + (float)LPITCH * (float)r + (float)(LPITCH - LTH) / 2.0f, vstart;
            const char *val_s = !it->ocount ? "→" : (na ? "—" : v7_options[it->ofirst + v]);
            /* 未选中行的弱状态（→ / — / 关）退为冷银灰，让已开启项和具体参数值 0.1 秒跳出 */
            int is_off = (val_s[0] == (char)0xE5 && val_s[1] == (char)0x85 && val_s[2] == (char)0xB3 && val_s[3] == 0); /* 关 */
            int dim_val = (r != row) && (!it->ocount || na || is_off);
            unsigned vf = dim_val ? F_SIDE_W : F_LIST;
            unsigned vpx = dim_val ? SIDE_PX : LPX;
            shown = r + 1;
            if (!set_font_text(c, L_NAME(r), it->z, F_LIST)) return 0;
            if (!set_font_text(c, L_VAL(r), val_s, vf)) return 0;
            put_text(c, L_VAL(r), LVAL_X, y + (dim_val ? 2.0f : 0.0f), LVAL_R - LVAL_X, LTH, vpx, AL_R);
            vstart = (float)LVAL_R - text_w(c->text[L_VAL(r)], vpx);   /* the name may use everything left of the value */
            if (vstart < (float)LVAL_X) vstart = (float)LVAL_X;
            place(c, L_NAME(r), LNAME_X, y, vstart - NAME_GAP - LNAME_X, LTH);
        } else if (a7_rail == 6u && r == 0) {   /* the stock-menu tab: one row that hands over to the original menu */
            float y = ROW0 + (float)(LPITCH - LTH) / 2.0f;
            shown = 1;
            if (!set_font_text(c, L_NAME(r), "打开原厂菜单", F_LIST) || !set_font_text(c, L_VAL(r), "→", F_LIST)) return 0;
            place(c, L_NAME(r), LNAME_X, y, LVAL_X - NAME_GAP - LNAME_X, LTH);
            put_text(c, L_VAL(r), LVAL_X, y, LVAL_R - LVAL_X, LTH, LPX, AL_R);
        } else {
            if (!set_font_text(c, L_NAME(r), "", F_LIST) || !set_text(c, L_VAL(r), "")) return 0;
        }
    }
    if (!show_cards(c, 1, shown, (gr && row < LROWS && a7_top + row < total) ? (int)row : (a7_rail == 6u && row == 0 ? 0 : -1))) return 0;
    if (!show_pos(c, a7_top + row + 1u, (gr && row < LROWS && a7_top + row < total) ? total : 0u, a7_top > 0u, a7_top + LROWS < total)) return 0;
    if (gr) {   /* strip: previous / current / next group, with the arrows of the keys that switch them */
        unsigned n = ct->gcount;
        strip[1] = v7_groups[ct->gfirst + g].z;
        if (n > 1) {
            join3(sb[0], "◀ ", v7_groups[ct->gfirst + (g + n - 1u) % n].z, "");
            join3(sb[2], "", v7_groups[ct->gfirst + (g + 1u) % n].z, " ▶");
            strip[0] = sb[0]; strip[2] = sb[2];
        }
    }
    {   /* the hint row describes the selected row */
        const char *hint = "";
        if (a7_hint_text) hint = a7_hint_text;
        else if (a7_rail == 6u) hint = k_desc_stock;
        else if (gr && row < LROWS && a7_top + row < total) hint = v7_item_desc[gr->ifirst + a7_top + row];
        return draw_frame(c, a7_rail, hint, strip, 1);
    }
}
/* option picker: the options of one item as list rows (name left; right: 当前 = the camera's value, 不可选 = the camera cannot be set to it), the highlighted option in
 * the band. The strip names the item and holds the page buttons (touch), the hint row is the prompt. product.c fills a7_pick.blocked before every draw. */
#define PICK_HINT "点选一项设定，MENU 返回"
static int update_pick(struct a7_gfx_context *c) {
    const struct v7_item *it = &v7_items[a7_pick.item];
    unsigned r, rows = pk_rows(), hl = a7_pick.cur - a7_pick.top, now = (unsigned)a7_v7_value[a7_pick.item];
    const char *strip[3];
    place_labels(c, 1);
    for (r = 0; r < QN; r++) {
        if (r < rows) {
            unsigned o = a7_pick.top + r;
            const char *mark = o == now ? "当前" : (a7_pick.blocked[r] ? "不可选" : "");
            float y = ROW0 + (float)LPITCH * (float)r + (float)(LPITCH - LTH) / 2.0f;
            /* custom LUT options (o>=6 on the 硬件LUT色彩 item) render in orange so they stand out from presets */
            int is_lut = it->z && (unsigned char)it->z[0]==0xE7 && (unsigned char)it->z[1]==0xA1 && (unsigned char)it->z[2]==0xAC;   /* 硬 in UTF-8 */
            unsigned name_font = (is_lut && o>=6 && r!=hl) ? F_SIDE_O : F_LIST;   /* orange off-band only; on the orange band use white */
            if (!set_font_text(c, L_NAME(r), v7_options[it->ofirst + o], name_font) ||
                !set_font_text(c, L_VAL(r), mark, (r != hl && o == now) ? F_SIDE_O : (r == hl ? F_QNAME_SEL : F_SIDE_W))) return 0;   /* orange off-band; white on orange band; silver for 不可选 */
            put_text(c, L_VAL(r), LVAL_X, y + 2.0f, LVAL_R - LVAL_X, LTH, SIDE_PX, AL_R);   /* 26 px sits higher in its label than the 30 px names */
            place(c, L_NAME(r), LNAME_X, y, (float)LVAL_R - text_w(mark, SIDE_PX) - NAME_GAP - LNAME_X, LTH);
        } else if (!set_font_text(c, L_NAME(r), "", F_LIST) || !set_text(c, L_VAL(r), "")) return 0;
    }
    if (!show_cards(c, 1, rows, (int)hl)) return 0;
    if (!show_pos(c, a7_pick.cur + 1u, a7_pick.n, 0, 0)) return 0;   /* strip 已显示 ▲ 上一页 / 下一页 ▼，右下角不再重复画箭头 */
    strip[0] = a7_pick.top > 0u ? "▲ 上一页" : "";
    strip[1] = it->z;
    strip[2] = a7_pick.top + LROWS < a7_pick.n ? "下一页 ▼" : "";
    if (!draw_frame(c, a7_rail, a7_hint_text ? a7_hint_text : PICK_HINT, strip, 1)) return 0;
    if (text_w(it->z, SIDE_PX) + 0.6f * (float)SIDE_PX + 2.0f > (float)STRIP_W) {   /* a long item name steps down to 22 px (white) instead of ending in an ellipsis */
        if (!set_font_text(c, L_STRIP(1), it->z, F_HINT)) return 0;
        put_text(c, L_STRIP(1), STRIP_X + (float)STRIP_W, STRIP_Y + 2.0f, STRIP_W, STRIP_H, HINT_PX, AL_C);
    }
    return 1;
}
/* index of the current value inside the 3-entry option strip (mirrors strip_text's window); -1 when the value is unavailable */
static int strip_cur_idx(unsigned qi) {
    const struct v7_item *it = &v7_items[QITEM(qi)];
    unsigned v = (unsigned)a7_v7_value[QITEM(qi)], n = it->ocount, w;
    if (n == 0) return 0;
    if (v >= n) return -1;
    w = (n <= 3) ? 0 : (v < 1 ? 0 : (v > n - 3 ? n - 3 : v - 1));
    return (int)(v - w);
}
int a7_gfx_update(struct a7_gfx_context *c, uint32_t row, uint32_t selected, uint32_t state) {
    char strip_buf[3][64];
    const char *strip[3];
    unsigned q;
    (void)state;
    if (tid() != c->report.owner_tid || c->label_live != A7_GFX_LABELS ||
        !c->report.constructed || c->report.uncertain) return 0;
    if (a7_pick.on) return update_pick(c);
    if (a7_rail != 0) return update_list(c, row);
    place_labels(c, 0);
    for (q = 0; q < QN; q++) {
        const struct v7_item *it = &v7_items[QITEM(q)];
        unsigned v = (unsigned)a7_v7_value[QITEM(q)];
        int na = it->ocount && v >= it->ocount;   /* unavailable in this state */
        const char *nm = it->z, *vt = !it->ocount ? "→" : (na ? "—" : v7_options[it->ofirst + v]);
        int sel = (row < QN && q == row);
        unsigned nf = fits_card(nm, 24) ? (sel ? F_QNAME_SEL : F_QNAME) : F_HINT;
        unsigned vf = fits_card(vt, 34) ? F_QVAL : F_QNAME_SEL;   /* 未选项目名用银灰退居次席，选中项和全部参数值保持亮白主角 */
        float ng[4], vg[4];
        name_val_geom(0, q, ng, vg);
        if (!set_font_text(c, L_NAME(q), nm, nf) || !set_font_text(c, L_VAL(q), vt, vf)) return 0;
        place(c, L_NAME(q), ng[0], ng[1] + (nf == F_HINT ? 1.0f : 0.0f), ng[2], ng[3]);
        place(c, L_VAL(q), vg[0], vg[1] + (vf == F_QVAL ? 0.0f : 5.0f), vg[2], vg[3]);
    }
    if (!show_cards(c, 0, QN, row < QN ? (int)row : -1)) return 0;
    if (!show_pos(c, (row < QN ? row : 0u) + 1u, QN, 0, 0)) return 0;
    strip_text(row < QN ? row : 0u, strip_buf);
    if (a7_strip_text) { strip_buf[0][0] = 0; join3(strip_buf[1], "", a7_strip_text, ""); strip_buf[2][0] = 0; }   /* editor prompt in place of the option strip */
    for (q = 0; q < 3; q++) strip[q] = strip_buf[q];
    (void)selected;
    return draw_frame(c, 0, a7_hint_text ? a7_hint_text : v7_item_desc[QITEM(row < QN ? row : 0u)], strip, a7_strip_text ? 1 : strip_cur_idx(row < QN ? row : 0u));
}

/* ---- 拍摄期迷你 HUD（P2-10）：独立图层 A7_HUD_LAYER_ID，仅 2 个 label（半透明深底条 + 24px 居中白字），仅在菜单关闭时存在 ---- */
static const uint8_t k_hud_bg[4] = {12, 12, 16, 224};
static int hud_absent(const struct a7_gfx_snapshot *s) {
    for (unsigned i = 0; i < s->layers; i++) if (s->layer[i].id == A7_HUD_LAYER_ID) return 0;
    for (unsigned i = 0; i < s->screens; i++) if (s->screen[i].id == A7_HUD_LAYER_ID) return 0;
    return 1;
}
int a7_hud_hide(struct a7_hud_context *h) {
    if (!h || !h->live) return 1;
    if (tid() != h->owner_tid) return 0;
    const struct a7_gfx_api *a = &h->api;
    if (h->layer) a->layer_active(h->layer, 0);
    for (int i = 1; i >= 0; i--) {
        if (h->labels[i]) { a->label_dtor(h->labels[i]); a->release(h->labels[i]); h->labels[i] = 0; }
    }
    for (unsigned i = 0; i < 2; i++) {
        if (h->font_ids[i] && h->font_ids[i] != 0xffffffffu) a->record_dtor(h->records[i]);
        h->records[i][0] = 0; h->records[i][1] = 0; h->font_ids[i] = 0;
    }
    if (h->layer) { a->layer_dtor(h->layer); a->release(h->layer); h->layer = 0; }
    h->text[0] = 0; h->live = 0;
    mp_trace_f("hudoff", 0, 0, 0);
    return 1;
}
int a7_hud_show(struct a7_hud_context *h, const struct a7_gfx_api *a, uint32_t owner, const char *msg) {
    if (!h || !a || !owner || !msg || !msg[0] || tid() != owner) return 0;
    if (h->exception) return 0;
    if (!h->live) {
        struct a7_gfx_snapshot snap;
        uint32_t lid = A7_HUD_LAYER_ID;
        if (!a7_gfx_snapshot(a, &snap) || !hud_absent(&snap) || !snap.widget) return 0;
        for (unsigned i = 0; i < sizeof(*h); i++) ((uint8_t *)h)[i] = 0;
        h->api = *a; h->owner_tid = owner;
        for (unsigned i = 0; i < 2; i++) {
            h->labels[i] = a->allocate(LABEL_BYTES);
            if (!h->labels[i]) { for (unsigned j = 0; j < i; j++) { a->release(h->labels[j]); h->labels[j] = 0; } return 0; }
        }
        static const uint8_t fsz[2] = {40, 24};
        const uint8_t *fcol[2] = {k_hud_bg, k_white};
        for (unsigned i = 0; i < 2; i++) {
            a->record_ctor(h->records[i]); a->font_ctor(h->fontbuf[i]);
            a->font_resource(h->fontbuf[i], FONT_RESOURCE); a->font_size(h->fontbuf[i], fsz[i]); a->font_color(h->fontbuf[i], fcol[i]);
            int ok = a->font_create((void *)(uintptr_t)h->fontbuf[i][0], h->records[i]);
            a->font_dtor(h->fontbuf[i]);
            if (!ok || (h->font_ids[i] = a->record_id(h->records[i])) == 0xffffffffu) {
                for (unsigned j = 0; j < i; j++) a->record_dtor(h->records[j]);
                for (unsigned j = 0; j < 2; j++) { a->release(h->labels[j]); h->labels[j] = 0; }
                return 0;
            }
        }
        h->layer = a->layer_create((void *)(uintptr_t)snap.widget, &lid);
        if (!h->layer) {
            for (unsigned j = 0; j < 2; j++) { a->record_dtor(h->records[j]); a->release(h->labels[j]); h->labels[j] = 0; }
            return 0;
        }
        a->layer_active(h->layer, 0);
        /* 顶部中段避开原厂 M/卡槽/分辨率 图标：x=136..504, y=54..94 */
        float bgp[2] = {136.0f, 52.0f};
        a->label_ctor(h->labels[0]); a->label_layer(h->labels[0], &lid);
        a->label_position(h->labels[0], bgp); a->label_size(h->labels[0], 400.0f, 46.0f);
        a->label_font(h->labels[0], h->font_ids[0]); label_style(a, h->labels[0]);
        a->label_text(h->labels[0], "█████████");
        float txp[2] = {144.0f, 60.0f};
        a->label_ctor(h->labels[1]); a->label_layer(h->labels[1], &lid);
        a->label_position(h->labels[1], txp); a->label_size(h->labels[1], 352.0f, 34.0f);
        a->label_font(h->labels[1], h->font_ids[1]); label_style(a, h->labels[1]);
        h->text[0] = 0; h->live = 1;
        mp_trace_f("hudon", (uint32_t)(uintptr_t)h->layer, lid, 0);
    }
    /* 文本有变化才更新并重新居中 */
    unsigned n = 0; int ch = 0;
    while (n < 63 && msg[n]) { if (h->text[n] != msg[n]) ch = 1; n++; }
    if (h->text[n]) ch = 1;
    if (ch) {
        for (unsigned j = 0; j < n; j++) h->text[j] = msg[j];
        h->text[n] = 0;
        float tw = text_w(h->text, 24), x = 136.0f + (360.0f - tw) / 2.0f;
        if (x < 142.0f) x = 142.0f;
        float txp[2] = {x, 60.0f};
        h->api.label_position(h->labels[1], txp);
        h->api.label_size(h->labels[1], 520.0f - x, 34.0f);
        h->api.label_text(h->labels[1], h->text);
    }
    h->api.layer_active(h->layer, 1);
    return 1;
}
