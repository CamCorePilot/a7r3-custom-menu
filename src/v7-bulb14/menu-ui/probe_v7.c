/* libproV7.so -- standalone bring-up probe for the v7 quick page.
 * Loaded by libsencore ProductInfo (dlopen("/usr/lib/libproXX.so"), then commandXXXX(packet)).
 * No host protocol, no constructors: everything happens inside commandA700.
 * Ops (input[0]): 1 init+draw, 2 up, 3 down, 4 left, 5 right, 6 ok, 7 destroy.
 * Reply: [0] status, [1] selection, [2] labels, [3] op, [4..7] libObj base (LE). */
#include <stdint.h>
#include <stddef.h>
#include "graphics.h"
#include "v7_screen.h"

/* no libc headers in this link mode (same approach as native_port.c) */
extern int open(const char *, int, ...), close(int), read(int, void *, unsigned);
extern long long pread64(int, void *, unsigned, long long);
extern void *malloc(size_t);
extern void free(void *);
extern char *strchr(const char *, int), *strstr(const char *, const char *);
extern int *__errno_location(void);

struct plugin_packet {
    const uint8_t *input;
    uint32_t input_size;
    uint32_t input_capacity;
    const uint8_t *output;
    uint32_t output_size;
    void (*output_free)(void *);
};

static struct a7_gfx_api g_api;
static struct v7s_context g_ctx;
static uint32_t g_base, g_state, g_sel;
static uint8_t g_reply[24];
static int g_memfd = -1;

static int read_mem(void *ctx, uint32_t addr, void *buf, uint32_t n) {
    (void)ctx;
    if (g_memfd < 0) g_memfd = open("/proc/self/mem", 0);
    return g_memfd >= 0 && pread64(g_memfd, buf, n, (long long)addr) == (long long)n;
}

static int hexdig(int c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : c >= 'A' && c <= 'F' ? c - 'A' + 10 : -1; }

static int has_sub(const char *p, const char *end, const char *needle) {
    unsigned n = 0, i;
    while (needle[n]) n++;
    if ((unsigned)(end - p) < n) return 0;
    for (; p + n <= end; p++) {
        for (i = 0; i < n; i++) if (p[i] != needle[i]) break;
        if (i == n) return 1;
    }
    return 0;
}

static int find_libobj(uint32_t *out) {
    static char buf[65536];
    int f = open("/proc/self/maps", 0);
    int n = 0, r;
    char *p, *end;
    if (f < 0) return 0;
    while (n < (int)sizeof(buf) - 1) {          /* procfs returns at most a page per read */
        r = (int)read(f, buf + n, sizeof(buf) - 1 - n);
        if (r <= 0) break;
        n += r;
    }
    close(f);
    if (n <= 0) return 0;
    buf[n] = 0;
    p = buf;
    while (p && *p) {
        end = p;
        while (end < buf + n && *end != '\n') end++;
        if (end >= buf + n) break;              /* incomplete last line */
        if (has_sub(p, end, "libObj.so")) {     /* bounded: never look into the next line */
            uint32_t a = 0;
            int d, seen = 0;
            for (const char *q = p; q < end && *q != '-'; q++) {
                d = hexdig((unsigned char)*q);
                if (d < 0) break;
                a = (a << 4) | (uint32_t)d;
                seen = 1;
            }
            if (seen && a) {
                *out = a;
                return 1;
            }
        }
        p = end + 1;
    }
    return 0;
}

static int bind_graphics(uint32_t b) {
    struct a7_gfx_api *a = &g_api;
    unsigned i;
    for (i = 0; i < sizeof(*a); i++) ((uint8_t *)a)[i] = 0;
    a->reader = read_mem;
    a->allocate = malloc;
    a->release = free;
    a->widget_global = b + 0x129f470u;
    a->engine_global = b + 0x129f40cu;
    a->resource_global = b + 0x129f3b8u;
    a->default_id = b + 0x129f460u;
    a->hidden_id = b + 0x129f434u;
    a->invisible_id = b + 0x129f418u;
    a->layer_create = (void *)(b + 0x5ccad1u);
    a->layer_dtor = (void *)(b + 0x5cae15u);
    a->layer_active = (void *)(b + 0x5cacb7u);
    a->label_ctor = (void *)(b + 0x3b9addu);
    a->label_dtor = (void *)(b + 0x3ba1d5u);
    a->label_layer = (void *)(b + 0x5c9095u);
    a->label_size = (void *)(b + 0x3ba129u);
    a->label_position = (void *)(b + 0x5c8fe5u);
    a->label_text = (void *)(b + 0x3b9717u);
    a->label_font = (void *)(b + 0x3b97f9u);
    a->font_ctor = (void *)(b + 0x777e53u);
    a->font_dtor = (void *)(b + 0x777e77u);
    a->font_resource = (void *)(b + 0x777eafu);
    a->font_size = (void *)(b + 0x777ecdu);
    a->font_color = (void *)(b + 0x777f09u);
    a->record_ctor = (void *)(b + 0x798cf5u);
    a->record_dtor = (void *)(b + 0x798d23u);
    a->record_id = (void *)(b + 0x798d31u);
    a->font_create = (void *)(b + 0x5c6091u);
    return 1;
}

static void put_base(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); }

static int do_init(void) {
    if (g_state) return 0;
    if (!find_libobj(&g_base)) return 1;
    if (!bind_graphics(g_base)) return 2;
    {
        uint32_t w = 0;
        if (!read_mem(0, g_base + 0x129f470u, &w, 4)) {
            read_mem(0, g_base + 0x129f470u, &w, 4);
            read_mem(0, g_base + 0x129f470u, &w, 4);
        }
        if (!w) return 34;
        if (!v7s_create(&g_ctx, &g_api, w)) return g_ctx.status ? g_ctx.status : 3;
    }
    g_sel = 0;
    if (!v7s_quick(&g_ctx, g_sel)) return 4;
    g_state = 1;
    return 0;
}

static int rerender(void) { return g_state && v7s_quick(&g_ctx, g_sel); }

#ifndef PROBE_SYMBOL
#define PROBE_SYMBOL commandA700
#endif
__attribute__((visibility("default"))) uint8_t PROBE_SYMBOL(struct plugin_packet *p) {
    uint8_t op = 0, status = 0;
    if (!p || !p->input || p->input_size < 1) return 0x81;
    op = p->input[0];
    switch (op) {
    case 0: status = 0; break;                     /* ping: dispatch check, no UI */
    case 9: {                                      /* diag: widget global read */
        uint32_t w = 0; int ok;
        if (!g_base) find_libobj(&g_base);
        ok = read_mem(0, g_base + 0x129f470u, &w, 4);
        g_reply[0] = 0x20; g_reply[1] = (uint8_t)ok; g_reply[3] = op;
        put_base(g_reply + 4, w);
        status = 0; break; }
    case 11: {                                     /* diag: UI globals */
        uint32_t v=0,w=0,e=0,r=0; int ok;
        if (!g_base) find_libobj(&g_base);
        ok = read_mem(0, g_base + 0x12d4c04u, &v, 4);
        read_mem(0, g_base + 0x129f470u, &w, 4);
        read_mem(0, g_base + 0x129f40cu, &e, 4);
        read_mem(0, g_base + 0x129f3b8u, &r, 4);
        g_reply[0] = 0x40; g_reply[1] = (uint8_t)ok; g_reply[3] = op;
        put_base(g_reply + 4, v); put_base(g_reply + 8, w);
        put_base(g_reply + 12, e); put_base(g_reply + 16, r);
        status = 0; break; }
    case 15: {                                     /* layer re-activate with clear */
        if (g_state && g_ctx.layer) {
            void (*clear)(void *, int) = (void (*)(void *, int))((uintptr_t)g_base + 0x5cace1u);
            void (*active)(void *, int) = (void (*)(void *, int))((uintptr_t)g_base + 0x5cacb7u);
            active(g_ctx.layer, 0); clear(g_ctx.layer, 1); active(g_ctx.layer, 1);
            if (!v7s_quick(&g_ctx, g_sel)) { status = 0x11; break; }
        }
        g_reply[0] = 0x71; g_reply[1] = (uint8_t)(g_state != 0); g_reply[3] = op;
        status = 0; break; }
    case 14: {                                     /* layer setClear(1) experiment */
        if (g_state && g_ctx.layer) {
            void (*clear)(void *, int) = (void (*)(void *, int))((uintptr_t)g_base + 0x5cace1u);
            clear(g_ctx.layer, 1);
            if (!v7s_quick(&g_ctx, g_sel)) { status = 0x11; break; }
        }
        g_reply[0] = 0x70; g_reply[1] = (uint8_t)(g_state != 0); g_reply[3] = op;
        status = 0; break; }
    case 13: {                                     /* diag: pread errno at widget addr */
        uint32_t w = 0; long long r; int en = 0;
        if (!g_base) find_libobj(&g_base);
        if (g_memfd < 0) g_memfd = open("/proc/self/mem", 0);
        r = g_memfd >= 0 ? pread64(g_memfd, &w, 4, (long long)(g_base + 0x129f470u)) : -999;
        en = *__errno_location();
        g_reply[0] = 0x60; g_reply[1] = (uint8_t)(r == 4); g_reply[3] = op;
        put_base(g_reply + 4, (uint32_t)r);
        put_base(g_reply + 8, (uint32_t)en);
        put_base(g_reply + 12, w);
        put_base(g_reply + 16, (uint32_t)g_memfd);
        status = 0; break; }
    case 12: {                                     /* diag: through the bound api */
        uint32_t w=0; int ok;
        if (!g_base) find_libobj(&g_base);
        bind_graphics(g_base);
        ok = g_api.reader ? g_api.reader(g_api.reader_context, g_api.widget_global, &w, 4) : -1;
        g_reply[0] = 0x50; g_reply[1] = (uint8_t)(ok == 1); g_reply[3] = op;
        put_base(g_reply + 4, (uint32_t)(uintptr_t)g_api.reader);
        put_base(g_reply + 8, g_api.widget_global);
        put_base(g_reply + 12, w);
        status = 0; break; }
    case 10: {                                     /* diag: ELF magic at libObj base */
        uint32_t m = 0; int ok;
        if (!g_base) find_libobj(&g_base);
        ok = read_mem(0, g_base, &m, 4);
        g_reply[0] = 0x30; g_reply[1] = (uint8_t)ok; g_reply[3] = op;
        put_base(g_reply + 4, m);
        status = 0; break; }
    case 1: status = (uint8_t)do_init(); break;
    case 2: if (!g_state) { status = 0x10; break; } g_sel = g_sel >= 4 ? g_sel - 4 : g_sel + 8; status = rerender() ? 0 : 0x11; break;
    case 3: if (!g_state) { status = 0x10; break; } g_sel = (g_sel + 4) % 12; status = rerender() ? 0 : 0x11; break;
    case 4: if (!g_state) { status = 0x10; break; } if (g_sel % 4) g_sel--; status = rerender() ? 0 : 0x11; break;
    case 5: if (!g_state) { status = 0x10; break; } if ((g_sel % 4) != 3) g_sel++; status = rerender() ? 0 : 0x11; break;
    case 6: status = g_state ? 0 : 0x10; break;
    case 7: if (g_state) v7s_destroy(&g_ctx); g_state = 0; break;
    default: status = 0x82; break;
    }
    if (op < 9 || op > 15) {
        g_reply[0] = status;
        g_reply[1] = (uint8_t)g_sel;
        g_reply[2] = (uint8_t)(g_ctx.label_live > 0xff ? 0xff : g_ctx.label_live);
        g_reply[3] = op;
        put_base(g_reply + 4, g_base);
        put_base(g_reply + 8, (uint32_t)(uintptr_t)g_ctx.layer);
    }
    p->output = g_reply;
    p->output_size = sizeof(g_reply);
    p->output_free = 0;
    return 1;   /* always deliver the reply; status byte carries the error */
}



