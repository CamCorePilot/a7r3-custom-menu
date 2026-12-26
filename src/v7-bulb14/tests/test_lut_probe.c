/* Host-side check of the read-only LUT survey state machine (menu-ui/lut_probe.c) with a fake camera. */
#include "lut_probe.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static struct {
    int style, style_ok, read_ok, bad_table, set_calls;
    uint8_t table_a[LP_BYTES], table_b[LP_BYTES];
    char log[64][8];
    uint32_t log_b[64], log_c[64];
    unsigned nlog, saves;
} fk;

static int read_windows(uint8_t out[LP_BYTES]) {
    if (!fk.read_ok) return 0;
    memcpy(out, (fk.style == 10) ? fk.table_a : fk.table_b, LP_BYTES);
    if (fk.bad_table) out[3] = 0x80;               /* a stray bit */
    return 1;
}
static int get_style(int *v) { if (!fk.style_ok) return 0; *v = fk.style; return 1; }
static void set_style(int v) { fk.style = v; fk.set_calls++; }
static void logf_(const char *tag, uint32_t a, uint32_t b, uint32_t c) {
    (void)a;
    if (fk.nlog < 64) { strncpy(fk.log[fk.nlog], tag, 7); fk.log[fk.nlog][7] = 0; fk.log_b[fk.nlog] = b; fk.log_c[fk.nlog] = c; fk.nlog++; }
}
static void save(uint32_t tag, uint32_t style, uint32_t hash, const uint8_t *t) { (void)tag; (void)style; (void)hash; (void)t; fk.saves++; }
static const struct lut_io IO = { read_windows, get_style, set_style, logf_, save };

static void reset(void) {
    memset(&fk, 0, sizeof fk);
    fk.style = 10; fk.style_ok = 1; fk.read_ok = 1;
    for (unsigned i = 0; i < LP_BYTES; i += 4) { fk.table_a[i] = (uint8_t)(i % 64); fk.table_b[i] = (uint8_t)((i + 5) % 64); fk.table_b[i + 1] = 1; }
}
static unsigned count(const char *tag) { unsigned n = 0; for (unsigned i = 0; i < fk.nlog; i++) n += !strcmp(fk.log[i], tag); return n; }
static void run(struct lut_probe *p, unsigned ticks) { while (ticks--) lut_probe_tick(p); }

int main(void) {
    static struct lut_probe p;
    const int styles[3] = { 10, 11, 12 };

    /* full survey: orig, three styles, restore; the style ends where it started */
    reset();
    lut_probe_init(&p, &IO, styles, 3);
    run(&p, 400);
    assert(fk.style == 10 && count("lutor") == 1 && count("lutsv") == 3 && count("lutrs") == 1);
    assert(fk.saves == 5 && fk.set_calls == 4);
    {   /* lutsv: style 10 same as before, 11 changes the table, 12 equals 11 */
        unsigned k = 0; uint32_t flags[3];
        for (unsigned i = 0; i < fk.nlog; i++) if (!strcmp(fk.log[i], "lutsv")) flags[k++] = fk.log_c[i] >> 16;
        assert(flags[0] == 0 && flags[1] == 1 && flags[2] == 0);
        for (unsigned i = 0; i < fk.nlog; i++) if (!strcmp(fk.log[i], "lutrs")) assert(fk.log_b[i] == 1 && fk.log_c[i] == 1);   /* table and style are back */
    }
    assert(count("lutch") == 0);

    /* passive polling logs one change, none while the table stays the same */
    fk.style = 11; run(&p, 25);                      /* somebody else changed the style: the table changes once */
    assert(count("lutch") == 1);
    run(&p, 100);
    assert(count("lutch") == 1);

    /* the page closes in the middle of the survey: the style goes back at once, nothing is set afterwards */
    reset();
    lut_probe_init(&p, &IO, styles, 3);
    run(&p, 31 + 1 + 5);                             /* orig read, first style set, settling */
    assert(fk.style == 10 && fk.set_calls == 1);     /* style 10 was set (same as the original) */
    run(&p, 12);                                     /* next style requested */
    assert(fk.set_calls >= 2);
    fk.style = 12;
    lut_probe_abort(&p);
    assert(fk.style == 10 && count("lutab") == 1);
    { int c = fk.set_calls; run(&p, 200); assert(fk.set_calls == c); }

    /* unreadable windows: the probe switches itself off and never touches the style */
    reset(); fk.read_ok = 0;
    lut_probe_init(&p, &IO, styles, 3);
    run(&p, 100);
    assert(count("lutro") == 1 && fk.set_calls == 0 && fk.saves == 0);

    /* a table with stray bits is refused too */
    reset(); fk.bad_table = 1;
    lut_probe_init(&p, &IO, styles, 3);
    run(&p, 100);
    assert(count("lutro") == 1 && fk.set_calls == 0);

    /* no readable style: only passive logging, no style changes */
    reset(); fk.style_ok = 0;
    lut_probe_init(&p, &IO, styles, 3);
    run(&p, 200);
    assert(fk.set_calls == 0 && count("lutor") == 1 && count("lutsv") == 0);

    /* the survey file is capped */
    reset();
    lut_probe_init(&p, &IO, styles, 3);
    run(&p, 100);
    for (unsigned n = 0; n < 200; n++) { fk.style = (n & 1) ? 10 : 11; run(&p, 11); }
    assert(fk.saves <= LP_MAX_SAVES);

    printf("lut_probe ok\n");
    return 0;
}
