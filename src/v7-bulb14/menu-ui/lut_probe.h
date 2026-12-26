/* Read-only survey of the CamCore hardware 3D LUT (see LUT_EVAL.md). The state machine reads the 1620-byte table through the 8 bank windows, logs every change,
 * and once per boot steps the creative style through its main values, reads the table after each one and puts the style back. Everything that touches the camera
 * goes through `struct lut_io`, so the logic is tested on the host (tests/test_lut_probe.c). It never writes the LUT. */
#ifndef A7_LUT_PROBE_H
#define A7_LUT_PROBE_H
#include <stdint.h>

#define LP_BYTES 1620u          /* 405 points x 4 bytes */
#define LP_MAX_STYLES 16u
#define LP_MAX_SAVES 60u        /* records written to the survey file per boot */

struct lut_io {
    int (*read_windows)(uint8_t out[LP_BYTES]);                      /* 1 = the table was read */
    int (*get_style)(int *value);                                    /* 1 = ok */
    void (*set_style)(int value);
    void (*log)(const char *tag, uint32_t a, uint32_t b, uint32_t c);
    void (*save)(uint32_t tag, uint32_t style, uint32_t hash, const uint8_t *table);   /* one record of the survey file */
};

struct lut_probe {
    const struct lut_io *io;
    int styles[LP_MAX_STYLES];
    unsigned nstyles, i, phase, wait, polls, changes, saves, heartbeat;
    int orig_style, have_style;
    uint32_t orig_hash, last_hash;
    uint8_t table[LP_BYTES];
};

uint32_t lp_hash(const uint8_t *p, unsigned n);
int lp_table_ok(const uint8_t *table);       /* every word is a packed triple of signed 7-bit values (no stray bits) */
void lut_probe_init(struct lut_probe *p, const struct lut_io *io, const int *styles, unsigned nstyles);
void lut_probe_tick(struct lut_probe *p);    /* every 100 ms while the page is up */
void lut_probe_abort(struct lut_probe *p);   /* the page is closing: put the style back at once */
#endif
