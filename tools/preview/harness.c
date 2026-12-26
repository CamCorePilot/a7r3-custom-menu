/* Desktop preview harness.
 * Runs the camera page renderer (src/a7r3-native-ui/menu-ui/graphics.c, included as is) against a recording
 * backend instead of the camera's widget system, and prints the labels of each requested scene as JSON.
 * Built as 32-bit x86 so integer and pointer sizes match the camera.
 *
 *   harness OUT.json SCENE...      SCENE = q<row>                       quick grid, selected cell row
 *                                          l<rail>.<group>.<top>.<row>  list page (rail 1..6)
 *                                          p<rail>.<item>.<cursor>[.<current>]  option picker of an item (tab <rail> lit, highlight on option <cursor>, camera value <current>)
 *   harness OUT.json --catalog     categories / groups / item counts of the generated menu data
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "graphics.c"

void mp_trace_f(const char *t, uint32_t a, uint32_t b, uint32_t c) { (void)t; (void)a; (void)b; (void)c; }
int a7_gfx_snapshot(const struct a7_gfx_api *a, struct a7_gfx_snapshot *s) { (void)a; (void)s; return 0; }

struct mlabel { float x, y, w, h; uint32_t font; int trunc; char text[64]; };
static void *m_alloc(size_t n) { return calloc(1, n > sizeof(struct mlabel) ? n : sizeof(struct mlabel)); }
static void *m_ctor(void *p) { return p; }
static void m_layer(void *p, const uint32_t *id) { (void)p; (void)id; }
static void m_size(void *p, float w, float h) { struct mlabel *m = p; m->w = w; m->h = h; }
static void m_pos(void *p, const float *xy) { struct mlabel *m = p; m->x = xy[0]; m->y = xy[1]; }
static void m_text(void *p, const char *t) { struct mlabel *m = p; strncpy(m->text, t, 63); m->text[63] = 0; }
static void m_font(void *p, uint32_t id) { ((struct mlabel *)p)->font = id; }
static void m_trunc(void *p, int on) { ((struct mlabel *)p)->trunc = on; }

#define FONT_BASE 0x100u

static void json_str(FILE *o, const char *s) {
    fputc('"', o);
    for (; *s; s++) {
        unsigned char ch = (unsigned char)*s;
        if (ch == '"' || ch == '\\') { fputc('\\', o); fputc(ch, o); }
        else if (ch < 0x20) fprintf(o, "\\u%04x", ch);
        else fputc(ch, o);
    }
    fputc('"', o);
}

static void dump_scene(struct a7_gfx_context *c, const char *spec, FILE *o, int first) {
    int n = 0;
    if (!first) fputs(",\n", o);
    fputs("{\"scene\":", o); json_str(o, spec); fputs(",\"labels\":[", o);
    for (unsigned k = 0; k < A7_GFX_LABELS; k++) {
        const struct mlabel *m = c->labels[k];
        unsigned idx = m->font - FONT_BASE;
        if (m->x < -1000.0f || !m->text[0] || idx >= F_COUNT) continue;
        fprintf(o, "%s{\"k\":%u,\"x\":%g,\"y\":%g,\"w\":%g,\"h\":%g,\"size\":%u,\"rgb\":[%u,%u,%u],\"a\":%u,\"trunc\":%d,\"text\":", n++ ? "," : "", k, m->x, m->y, m->w, m->h,
                (unsigned)k_fonts[idx].size, k_fonts[idx].rgba[0], k_fonts[idx].rgba[1], k_fonts[idx].rgba[2], (unsigned)k_fonts[idx].rgba[3], m->trunc);
        json_str(o, m->text);
        fputc('}', o);
    }
    fputs("]}", o);
}

static void dump_catalog(FILE *o) {
    fputs("{\"cats\":[", o);
    for (unsigned i = 0; i < V7_CAT_COUNT; i++) {
        const struct v7_cat *ct = &v7_cats[i];
        fprintf(o, "%s{\"name\":", i ? "," : ""); json_str(o, ct->z); fputs(",\"groups\":[", o);
        for (unsigned g = 0; g < ct->gcount; g++) {
            const struct v7_group *gr = &v7_groups[ct->gfirst + g];
            fprintf(o, "%s{\"name\":", g ? "," : ""); json_str(o, gr->z); fprintf(o, ",\"items\":%u}", (unsigned)gr->icount);
        }
        fputs("]}", o);
    }
    fputs("]}\n", o);
}

int main(int argc, char **argv) {
    static struct a7_gfx_context C;
    struct a7_gfx_context *c = &C;
    FILE *o;
    unsigned k, i;
    if (argc < 3) { fprintf(stderr, "usage: harness OUT.json (--catalog | SCENE...)\n"); return 2; }
    o = fopen(argv[1], "wb");
    if (!o) { fprintf(stderr, "cannot write %s\n", argv[1]); return 2; }
    if (!strcmp(argv[2], "--catalog")) { dump_catalog(o); fclose(o); return 0; }

    c->api.allocate = m_alloc;
    c->api.label_ctor = m_ctor; c->api.label_layer = m_layer; c->api.label_size = m_size;
    c->api.label_position = m_pos; c->api.label_text = m_text; c->api.label_font = m_font;
    c->api.label_trunc = m_trunc;
    for (i = 0; i < F_COUNT; i++) c->font_ids[i] = FONT_BASE + i;
    for (k = 0; k < A7_GFX_LABELS; k++) {   /* same start state as a7_gfx_create */
        float pos[2], w, h;
        c->labels[k] = m_alloc(LABEL_BYTES);
        label_geom(k, pos, &w, &h);
        m_pos(c->labels[k], pos); m_size(c->labels[k], w, h);
        m_font(c->labels[k], c->font_ids[(k == L_TITLE) ? F24W : F16W]);
        label_style(&c->api, c->labels[k]);
    }
    geo_reset();
    c->label_live = A7_GFX_LABELS;
    c->report.owner_tid = tid();
    c->report.constructed = 1;
    a7_v7_values_reset();

    fputs("[\n", o);
    for (i = 2; i < (unsigned)argc; i++) {
        unsigned r, g, t, v, row = 0;
        pk_close();
        if (argv[i][0] == 'q') { a7_rail = a7_group = a7_top = 0; row = (unsigned)atoi(argv[i] + 1); }
        else if (sscanf(argv[i], "l%u.%u.%u.%u", &r, &g, &t, &row) == 4) { a7_rail = r; a7_group = g; a7_top = t; }
        else if (sscanf(argv[i], "p%u.%u.%u.%u", &r, &g, &t, &v) >= 3 && g < V7_ITEM_COUNT) {
            a7_rail = r; a7_group = a7_top = 0;
            if (sscanf(argv[i], "p%u.%u.%u.%u", &r, &g, &t, &v) == 4) a7_v7_value[g] = (int16_t)v;
            if (!pk_open(g, v7_items[g].ocount, t)) { fprintf(stderr, "scene %s: no options\n", argv[i]); fclose(o); return 2; }
            for (k = 0; k < PK_ROWS; k++)   /* what product.c's pick_sync marks (without the focus-area alternative table) */
                a7_pick.blocked[k] = v7_proc_id[g] >= 0 && a7_pick.top + k < a7_pick.n && v7_optval[v7_items[g].ofirst + a7_pick.top + k] < 0;
        }
        else { fprintf(stderr, "bad scene %s\n", argv[i]); fclose(o); return 2; }
        if (!a7_gfx_update(c, row, 0, 0)) { fprintf(stderr, "scene %s: renderer refused to draw\n", argv[i]); fclose(o); return 1; }
        dump_scene(c, argv[i], o, i == 2);
    }
    fputs("\n]\n", o);
    fclose(o);
    return 0;
}
