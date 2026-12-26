/* Host-side check of the blind-write test script (menu-ui/lut_blind.c) with a fake camera. */
#include "lut_blind.h"
#ifdef LB_LADDER
#include "lut_ladder.h"
#endif
#ifdef LB_TINT_TABLE
#include "lut_warm_table.h"
#endif
#include <assert.h>
#include <stdio.h>
#include <string.h>

static struct {
    int style, style_ok, set_calls, writes, w_ok;
    unsigned w_base[16];
    uint32_t w_word[16];
    int last_set[8];
    char log[96][8];
    unsigned nlog, redraws;
} fk;

static int write_table(unsigned b, const uint32_t *w, uint32_t rb[3]) {
    if (fk.writes < 16) { fk.w_base[fk.writes] = b; fk.w_word[fk.writes] = w[0]; }
#ifdef LB_LADDER
    /* whole tables: test_lut_ladder checks their content */
#elif defined(LB_TINT_TABLE)
    assert(w[0] == lut_warm_words[0] && w[48] == lut_warm_words[48] &&
           w[LB_WORDS - 1] == lut_warm_words[LB_WORDS - 1] && w[1] != w[0]);   /* the real warm table, slot order intact */
#else
    for (unsigned i = 1; i < LB_WORDS; i++) assert(w[i] == w[0]);          /* every word of a uniform table is the same */
#endif
    fk.writes++; rb[0] = w[0]; rb[1] = w[1]; rb[2] = w[2];
    return fk.w_ok;
}
static int sample(unsigned b, uint32_t o[3]) { o[0] = b + 1; o[1] = 2; o[2] = 1; return 1; }
static int get_style(int *v) { if (!fk.style_ok) return 0; *v = fk.style; return 1; }
static void set_style(int v) { if (fk.set_calls < 8) fk.last_set[fk.set_calls] = v; fk.style = v; fk.set_calls++; }
static void logf_(const char *t, uint32_t a, uint32_t b, uint32_t c) { (void)a; (void)b; (void)c; if (fk.nlog < 96) { strncpy(fk.log[fk.nlog], t, 7); fk.log[fk.nlog][7] = 0; fk.nlog++; } }
static void redraw(void) { fk.redraws++; }
static const struct lb_io IO = { write_table, sample, get_style, set_style, logf_, redraw };

static void reset(void) { memset(&fk, 0, sizeof fk); fk.style = 3; fk.style_ok = 1; fk.w_ok = 1; }
static unsigned count(const char *t) { unsigned n = 0; for (unsigned i = 0; i < fk.nlog; i++) n += !strcmp(fk.log[i], t); return n; }
static void run(struct lut_blind *p, unsigned n) { while (n--) lut_blind_tick(p); }

#if defined(LB_GUARD) && !defined(LB_NOKICK)
#define EXTRA_FIN 1   /* the cast is written once more when the script ends */
#else
#define EXTRA_FIN 0
#endif

int main(void) {
    static struct lut_blind p;
#ifdef LB_LADDER   /* 11 arms, every step writes the table of arm n */
    enum { NW = 11 };
    static const unsigned base[NW] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
    static uint32_t word[NW]; for (unsigned k = 0; k < NW; k++) word[k] = lut_ladder[k][0];

    static const char *const DONE_LABEL = "色阶试验完成";
#elif defined(LB_TINT_TABLE) && defined(LB_TINT2)
    enum { NW = 2 };
    static const unsigned base[NW] = { 0, 1 };
    static const uint32_t word[NW] = { 0, 0 };
    static const char *const DONE_LABEL = "暖调保留中：半按快门退出，拍照并回放";
#elif defined(LB_TINT_TABLE)
    enum { NW = 1 };
    static const unsigned base[NW] = { 0 };
    static const uint32_t word[NW] = { 0 };
    static const char *const DONE_LABEL = "暖调保留中：半按快门退出，拍照并回放";
#elif defined(LB_TINT2)
    enum { NW = 2 };
    static const unsigned base[NW] = { 0, 1 };
    static const uint32_t word[NW] = { 0x28, 0x28 };
    static const char *const DONE_LABEL = "红色偏色保留中：半按快门退出，拍照并回放";
#elif defined(LB_TINT)
    enum { NW = 1 };
    static const unsigned base[NW] = { 0 };
    static const uint32_t word[NW] = { 0x28 };
    static const char *const DONE_LABEL = "红色偏色保留中：半按快门退出，拍照并回放";
#else
    enum { NW = 6 };
    static const unsigned base[NW] = { 0, 0, 0, 0, 1, 1 };
    static const uint32_t word[NW] = { 0x28, 0x2800, 0x1e0000, 0, 0x28, 0 };
    static const char *const DONE_LABEL = "盲写试验完成，请关机再开机";
#endif

    /* the whole script: six writes in order, then the style kick (other style, then back), then the end */
    reset();
    lut_blind_init(&p, &IO, 9);
    run(&p, 1000);
    assert(fk.writes == NW + EXTRA_FIN + (int)count("lutgd") && lut_blind_steps() == NW);
#ifdef LB_LADDER
    for (unsigned i = 0; i < NW; i++) if (!(fk.w_base[i] == base[i] && fk.w_word[i] == word[i])) {
        fprintf(stderr, "ladder check failed at step %u: base %u word %u expect word %u \n", i, fk.w_base[i], fk.w_word[i], word[i]);
        return 1;
    }
#else
    for (unsigned i = 0; i < NW; i++) assert(fk.w_base[i] == base[i] && fk.w_word[i] == word[i]);
#endif
#if 0
    assert(fk.set_calls == 2 && fk.style == 3);   /* the ladder keeps the kick; the emulator build adds LB_NOKICK */
#elif defined(LB_NOKICK)
    assert(fk.set_calls == 0 && fk.style == 3 && count("lutkk") == 0);
#else
    assert(fk.set_calls == 2 && fk.last_set[0] == 9 && fk.last_set[1] == 3 && fk.style == 3);
#endif
#if defined(LB_LADDER) || defined(LB_TINT_TABLE)
    assert(count("lutw") == NW && count("lutwt") == NW && count("lutend") == 1 && count("lutbs") == 1);
#else
    assert(count("lutw") == NW && count("lutwr") == NW && count("lutend") == 1 && count("lutbs") == 1);
#endif
    #ifdef LB_NOKICK
    assert(fk.redraws >= NW + 1 && !strcmp(lut_blind_label(&p), DONE_LABEL));
#else
    assert(fk.redraws >= NW + 3 && !strcmp(lut_blind_label(&p), DONE_LABEL));
#endif   /* every step, the kick and the end repaint the page */
    assert(lut_blind_done(&p) && count("lutac") >= (NW == 6 ? 40 : 10));                           /* sampled during the holds */
    { unsigned n = count("lutac"); run(&p, 250); assert(count("lutac") == n + 2 || count("lutac") == n + 3); }   /* afterwards once every 10 s */

#ifndef LB_LADDER   /* the ladder build only keeps the scripts above */
#ifndef LB_NOKICK
#ifdef LB_GUARD
    /* the cast is written again after every style change (kick: two changes, three writes each at most) and once more at the end */
    reset();
    lut_blind_init(&p, &IO, 9);
    run(&p, 1000);
    assert(count("lutgs") == 2 && count("lutgd") >= 4 && count("lutfin") == 1);
    assert(fk.writes == NW + (int)count("lutgd") + 1);
#endif
    /* the page closes while the other style is set: the original style comes back at once */
    reset();
    lut_blind_init(&p, &IO, 9);
    while (fk.set_calls == 0) lut_blind_tick(&p);
    assert(fk.style == 9);
    lut_blind_abort(&p);
    assert(fk.style == 3 && count("lutab") == 1);
    { int c = fk.set_calls; run(&p, 300); assert(fk.set_calls == c); }

#endif
#endif   /* LB_LADDER */
    /* aborting while only writing leaves the style alone */
    reset();
    lut_blind_init(&p, &IO, 9);
    run(&p, 100);
    lut_blind_abort(&p);
    assert(fk.set_calls == 0 && count("lutab") == 0);

    /* no readable creative style: the tables are still written, the style is never touched */
#ifndef LB_LADDER   /* the ladder arms are arm numbers 0..10; past the last arm it writes arm 10 for all 11 steps */
    reset(); fk.style_ok = 0;
    lut_blind_init(&p, &IO, 9);
    run(&p, 1000);
    assert(fk.writes == NW + EXTRA_FIN && fk.set_calls == 0 && count("lutend") == 1);
#endif

    /* a failed write is logged and the script goes on */
    reset(); fk.w_ok = 0;
    lut_blind_init(&p, &IO, 9);
    run(&p, 1000);
    assert(fk.writes == NW + EXTRA_FIN + (int)count("lutgd") && count("lutw") == NW);

    printf("lut_blind ok\n");
    return 0;
}
