/* Blind-write test of the CamCore hardware 3D LUT (see LUT_EVAL.md, section 9). The LUT windows cannot be read back on the camera, so the test writes uniform
 * tables (a colour cast per colour channel, then zeros) and the person looks at the live view. Between the writes it samples the write-control register in a tight loop to
 * see whether the RTOS keeps rewriting the LUT, and it finally kicks the creative style to see whether that makes the camera rebuild its own table. All camera
 * access goes through `struct lb_io`, so the state machine is tested on the host (tests/test_lut_blind.c). */
#ifndef A7_LUT_BLIND_H
#define A7_LUT_BLIND_H
#include <stdint.h>

#define LB_WORDS 405u

struct lb_io {
    int (*write_table)(unsigned base_idx, const uint32_t *words, uint32_t rb[3]);   /* 1 = written; rb = first words read back from window 0 (garbage on the camera) */
    int (*sample)(unsigned base_idx, uint32_t out[3]);                              /* [0] reads that saw control == 1, [1] changes of control, [2] OR of the status register */
    int (*get_style)(int *value);
    void (*set_style)(int value);
    void (*log)(const char *tag, uint32_t a, uint32_t b, uint32_t c);
    void (*redraw)(void);                                                           /* the label (below) changed: repaint the page; may be 0 */
};

struct lut_blind {
    const struct lb_io *io;
    unsigned step, wait, since_sample, in_kick;
    int orig_style, have_style, other_style;
    int seen_style, tint_valid;                 /* LB_GUARD: the last creative style seen, and the cast that is on */
    unsigned guard_clock, tint_base;
    uint32_t tint_word;
    const uint32_t *tint_table;                 /* LB_TINT_TABLE: the full 405-word table to keep writing (0 = uniform tint_word) */
    uint32_t words[LB_WORDS];
};

void lut_blind_init(struct lut_blind *p, const struct lb_io *io, int other_style);
void lut_blind_tick(struct lut_blind *p);    /* every 100 ms while the page is up */
void lut_blind_abort(struct lut_blind *p);   /* the page is closing: put the creative style back (the LUT stays as it is until the next camera restart) */
unsigned lut_blind_steps(void);
int lut_blind_done(const struct lut_blind *p);   /* the script has ended (the cast written last stays: tint_word) */
const char *lut_blind_label(const struct lut_blind *p);   /* what the test is doing now, for the hint row of the page (shown over the live view, so the person can say which step showed which colour) */
void lut_blind_adopt(struct lut_blind *p, const uint32_t *table);   /* menu mode: no script, the keeper holds this table from now on */
#ifdef A7_LUT_MENU
const uint32_t *lut_menu_table(unsigned opt);   /* 0 = neutral, 1 = warm, 2 = cool (405 words, hardware slot order) */
int lut_custom_valid(const uint32_t *w, unsigned n);   /* imported payload sanity: word count + packed-word rules */
#endif
#endif
