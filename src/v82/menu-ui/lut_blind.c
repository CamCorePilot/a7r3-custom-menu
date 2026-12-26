#include "lut_blind.h"

/* the script: which CamCore instance, what every one of the 405 words is, how long the picture is watched (100 ms ticks).
 * word layout: ((high & 0x7f) << 16) | ((mid & 0x7f) << 8) | (low & 0x7f); the channel of each byte is what the picture will tell (+40 = 0x28, +30 = 0x1e) */
struct step { uint8_t base; uint32_t word; uint16_t hold; const char *what; };   /* what = the label shown on the page */
#ifdef LB_LADDER
#include <stdint.h>
#include "lut_ladder.h"   /* emulator colour test: one arm per step, a whole table per step instead of a uniform word */
static const struct step SCRIPT[] = {
    { 0, 0, 40, "0 原样" },      { 0, 1, 40, "1 Y-1 全部" },  { 0, 2, 40, "2 Cb-1 全部" }, { 0, 3, 40, "3 Cr-1 全部" },
    { 0, 4, 40, "4 Cb+1 全部" }, { 0, 5, 40, "5 Cr+1 全部" }, { 0, 6, 40, "6 Y-1 只Y0" },  { 0, 7, 40, "7 Y-1 只Cr8" },
    { 0, 8, 40, "+16 全部" },    { 0, 9, 40, "Cr+16 全部" },  { 0, 10, 40, "Cb+16 全部" },
};
#define LB_STEP_TABLE(lut, w, arm) do { const uint32_t *t = lut[arm]; for (unsigned i = 0; i < LB_WORDS; i++) (w)[i] = t[i]; } while (0)   /* arm = the row number */
#define LABEL_DONE "色阶试验完成"
#define LABEL_KICKED LABEL_DONE
#elif defined(LB_TINT_TABLE)
/* the real warm 405-word table (build flag LB_TINT_TABLE), kept by the resident watcher; no emulator selftest here */
#include "lut_warm_table.h"
#ifdef LB_TINT2   /* both CamCore instances: the second one may be the still-capture pipeline */
static const struct step SCRIPT[] = { { 0, 0, 100, "1/2 基址0 写入暖调表" }, { 1, 0, 100, "2/2 基址1 也写入暖调表" } };
#else
static const struct step SCRIPT[] = { { 0, 0, 150, "1/1 暖调表已写入，看画面" } };
#endif
#define LABEL_DONE "暖调保留中：半按快门退出，拍照并回放"
#define LABEL_KICKED "风格已切回：暖调还在吗？"
#elif defined(LB_TINT)
/* tint-and-leave (build flag LB_TINT): one red cast, then the style kick, then the tint stays until the camera restarts: the person takes a photo and looks at it */
#ifdef LB_TINT2   /* both CamCore instances: the second one may be the still-capture pipeline */
static const struct step SCRIPT[] = { { 0, 0x000028u, 100, "1/2 基址0 写入红色，看画面" }, { 1, 0x000028u, 100, "2/2 基址1 也写入红色" } };
#else
static const struct step SCRIPT[] = { { 0, 0x000028u, 150, "1/1 红色偏色已写入，看画面" } };
#endif
#define LABEL_DONE "红色偏色保留中：半按快门退出，拍照并回放"
#define LABEL_KICKED "风格已切回：红色还在吗？"
#else
static const struct step SCRIPT[] = {
    { 0, 0x000028u, 120, "1/6 基址0 低字节+40" },
    { 0, 0x002800u, 80,  "2/6 基址0 中字节+40" },
    { 0, 0x1e0000u, 80,  "3/6 基址0 高字节+30" },
    { 0, 0x000000u, 50,  "4/6 基址0 清零" },
    { 1, 0x000028u, 100, "5/6 基址1 低字节+40" },
    { 1, 0x000000u, 50,  "6/6 基址1 清零" },
};
#define LABEL_DONE "盲写试验完成，请关机再开机"
#define LABEL_KICKED "风格已切回，观察是否恢复"
#endif
#define NSTEPS ((unsigned)(sizeof SCRIPT / sizeof SCRIPT[0]))
enum { WAIT_START = 30, KICK_SET = 12, KICK_BACK = 15, KICK_HOLD = 60, SAMPLE_EVERY = 10, DONE = 0xffffu };

unsigned lut_blind_steps(void) { return NSTEPS; }
int lut_blind_done(const struct lut_blind *p) { return p->step == DONE; }

const char *lut_blind_label(const struct lut_blind *p) {
    if (p->step < NSTEPS) return p->have_style == 0 ? "盲写试验：马上开始，别动" : SCRIPT[p->step].what;
    if (p->step == DONE) return LABEL_DONE;
    return p->in_kick == 3 ? LABEL_KICKED : "切换创意风格再切回";
}
static void redraw(struct lut_blind *p) { if (p->io->redraw) p->io->redraw(); }

void lut_blind_init(struct lut_blind *p, const struct lb_io *io, int other_style) {
    unsigned i;
    for (i = 0; i < (unsigned)sizeof *p; i++) ((uint8_t *)p)[i] = 0;
    p->io = io;
    p->other_style = other_style;
    p->wait = WAIT_START;
}

static void start_step(struct lut_blind *p) {
    unsigned at = p->step, arm, hold, bi;   /* one read per step member, into locals: under zig cc a repeated load of a const struct member can give the next member's value */
    const struct step *s = &SCRIPT[at];
    uint32_t rb[3] = { 0, 0, 0 };
    int ok;
    arm = s->word; hold = s->hold; bi = s->base;
#ifdef LB_STEP_TABLE
    LB_STEP_TABLE(lut_ladder, p->words, arm);
    p->tint_table = lut_ladder[arm];   /* the resident watcher keeps this arm */
    p->tint_valid = 1; p->tint_base = bi; p->seen_style = p->orig_style; p->guard_clock = 0;
#elif defined(LB_TINT_TABLE)
    for (unsigned i = 0; i < LB_WORDS; i++) p->words[i] = lut_warm_words[i];
    p->tint_table = lut_warm_words;
    p->tint_valid = 1; p->tint_base = bi; p->seen_style = p->orig_style; p->guard_clock = 0;
#else
    for (unsigned i = 0; i < LB_WORDS; i++) p->words[i] = arm;
#endif
    ok = p->io->write_table(bi, p->words, rb);
#if !defined(LB_STEP_TABLE) && !defined(LB_TINT_TABLE)
    if (arm) { p->tint_valid = 1; p->tint_base = bi; p->tint_word = arm; p->seen_style = p->orig_style; p->guard_clock = 0; }
#endif
    p->io->log("lutw", at, (bi << 16) | (uint32_t)ok, arm);
#if defined(LB_STEP_TABLE) || defined(LB_TINT_TABLE)
    p->io->log("lutwt", at, arm, arm == at);   /* the arm the table copy wrote; one member read per expression (see start_step) */
#else
    p->io->log("lutwr", rb[0], rb[1], rb[2]);
#endif
    p->wait = hold;
    p->since_sample = 0;
    redraw(p);
}

static void sample(struct lut_blind *p, unsigned base) {
    uint32_t o[3] = { 0, 0, 0 };
    if (p->io->sample(base, o)) p->io->log("lutac", p->step, o[0], (o[1] << 16) | (o[2] & 0xffffu));
}

#ifdef LB_GUARD
/* the camera rewrites its own LUT after a creative-style change (seen on the camera: our cast vanished at the style kick): watch the style and write the cast again
 * 0.4, 1.0 and 2.0 s after every change (the camera's rewrite may come late) */
static void write_tint(struct lut_blind *p, const char *why) {
    uint32_t rb[3] = { 0, 0, 0 };
    for (unsigned i = 0; i < LB_WORDS; i++) p->words[i] = p->tint_word;
    p->io->log(why, p->tint_base, (uint32_t)p->io->write_table(p->tint_base, p->words, rb), p->tint_word);
}
static void guard(struct lut_blind *p) {
    int cur = 0;
    if (!p->tint_valid || p->have_style <= 0) return;
    if (p->io->get_style(&cur) && cur != p->seen_style) { p->seen_style = cur; p->guard_clock = 1; p->io->log("lutgs", (uint32_t)cur, 0, 0); }
    if (p->guard_clock) {
        unsigned t = p->guard_clock++;
        if (t == 4 || t == 10 || t == 20) write_tint(p, "lutgd");
        if (t >= 20) p->guard_clock = 0;
    }
}
#endif

void lut_blind_tick(struct lut_blind *p) {
    int cur = 0;
#ifdef LB_GUARD
    guard(p);
#endif
    if (p->step == DONE) {
        if (++p->since_sample >= 10 * SAMPLE_EVERY) { p->since_sample = 0; sample(p, 0); }   /* afterwards: one sample every 10 s */
        return;
    }
    if (p->wait && --p->wait) {
        if (p->step < NSTEPS && ++p->since_sample >= SAMPLE_EVERY) { p->since_sample = 0; sample(p, SCRIPT[p->step].base); }
        return;
    }
    if (p->step == 0 && !p->in_kick && !p->have_style) {   /* first tick after the start delay: remember the creative style */
        p->have_style = p->io->get_style(&p->orig_style) ? 1 : -1;
        p->io->log("lutbs", p->have_style > 0 ? (uint32_t)p->orig_style : 0xffffu, NSTEPS, 0);
        start_step(p);
        return;
    }
    if (p->step < NSTEPS) {                         /* the hold of the current step is over: next step, or the style kick after the last one */
        if (++p->step < NSTEPS) { start_step(p); return; }
#ifdef LB_NOKICK   /* no style kick: the camera's own LUT rewrites are left to happen (or not) by themselves */
        p->io->log("lutend", 0, 0, 0);
        p->step = DONE;
        p->since_sample = 0;
        redraw(p);
        return;
#endif
        p->in_kick = 1;
        if (p->have_style > 0 && p->other_style == p->orig_style) p->other_style++;   /* never kick to the style it already has */
        if (p->have_style > 0) { p->io->set_style(p->other_style); p->io->log("lutkk", 1, (uint32_t)p->other_style, 0); }
        p->wait = KICK_SET;
        redraw(p);
        return;
    }
    if (p->in_kick == 1) {
        if (p->have_style > 0) p->io->set_style(p->orig_style);
        p->io->log("lutkk", 2, (uint32_t)p->orig_style, p->have_style > 0 && p->io->get_style(&cur) ? (uint32_t)cur : 0xffffu);
        p->in_kick = 2;
        p->wait = KICK_BACK;
        return;
    }
    if (p->in_kick == 2) { p->in_kick = 3; p->wait = KICK_HOLD; p->io->log("lutkk", 3, 0, 0); redraw(p); return; }
    p->io->log("lutend", 0, 0, 0);
#ifdef LB_GUARD
    if (p->tint_valid) write_tint(p, "lutfin");
#endif
    p->step = DONE;
    p->since_sample = 0;
    redraw(p);
}

void lut_blind_abort(struct lut_blind *p) {
    if (p->in_kick == 1 || p->in_kick == 2) {
        if (p->have_style > 0) p->io->set_style(p->orig_style);
        p->in_kick = 3;
        p->io->log("lutab", (uint32_t)p->orig_style, 0, 0);
    }
}

void lut_blind_adopt(struct lut_blind *p, const uint32_t *table) {
    unsigned i;
    for (i = 0; i < (unsigned)sizeof *p; i++) ((uint8_t *)p)[i] = 0;
    p->tint_table = table;
    p->tint_valid = 1;
    p->step = DONE;
}

#ifdef A7_LUT_MENU
#include "lut_warm_table.h"
#include "lut_cool_table.h"
#include "lut_astro_red_table.h"
#include "lut_acros_table.h"
#include "lut_film_nc_table.h"
static const uint32_t lut_menu_zero[LB_WORDS];
const uint32_t *lut_menu_table(unsigned opt) {
    if (opt == 1) return lut_warm_words;   /* if/else, not a ternary chain: zig cc 0.17.1 misfolds the chained form */
    if (opt == 2) return lut_cool_words;
    if (opt == 3) return lut_astro_red_words;
    if (opt == 4) return lut_acros_words;
    if (opt == 5) return lut_film_nc_words;
    return lut_menu_zero;
}

int lut_custom_valid(const uint32_t *w, unsigned n) {
    if (n != LB_WORDS) return 0;
    for (unsigned i = 0; i < n; i++) if ((w[i] >> 24) || (w[i] & 0x808080u)) return 0;
    return 1;
}
#endif
