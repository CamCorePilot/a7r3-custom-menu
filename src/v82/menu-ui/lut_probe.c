#include "lut_probe.h"

enum { P_WAIT0, P_ORIG, P_SET, P_SETTLE, P_RESTORE, P_RSETTLE, P_PASSIVE, P_OFF };
#define WAIT_START 30u     /* 3 s after the page came up */
#define WAIT_STYLE 12u     /* 1.2 s for the camera to apply a style */
#define WAIT_BACK 15u
#define POLL_EVERY 10u     /* passive polling: once a second */
#define HEARTBEAT 600u     /* a line every minute */

uint32_t lp_hash(const uint8_t *p, unsigned n) {
    uint32_t h = 0x811c9dc5u;
    while (n--) h = (h ^ *p++) * 0x01000193u;
    return h;
}

int lp_table_ok(const uint8_t *t) {
    for (unsigned i = 0; i < LP_BYTES; i += 4) {
        uint32_t w = (uint32_t)t[i] | (uint32_t)t[i + 1] << 8 | (uint32_t)t[i + 2] << 16 | (uint32_t)t[i + 3] << 24;
        if (w & ~0x7F7F7Fu) return 0;
    }
    return 1;
}

static unsigned nonzero(const uint8_t *t) {
    unsigned n = 0;
    for (unsigned i = 0; i < LP_BYTES; i += 4) n += (t[i] | t[i + 1] | t[i + 2] | t[i + 3]) != 0;
    return n;
}

void lut_probe_init(struct lut_probe *p, const struct lut_io *io, const int *styles, unsigned nstyles) {
    unsigned i;
    for (i = 0; i < (unsigned)sizeof *p; i++) ((uint8_t *)p)[i] = 0;
    p->io = io;
    for (i = 0; i < nstyles && i < LP_MAX_STYLES; i++) p->styles[i] = styles[i];
    p->nstyles = i;
    p->phase = P_WAIT0;
    p->wait = WAIT_START;
}

/* read the table; 0 = unreadable or not a valid table (the probe then switches itself off) */
static int load(struct lut_probe *p) {
    if (!p->io->read_windows(p->table)) { p->io->log("lutro", 0, 0, 0); return 0; }
    if (!lp_table_ok(p->table)) { p->io->log("lutro", 1, lp_hash(p->table, LP_BYTES), nonzero(p->table)); return 0; }
    return 1;
}

static void record(struct lut_probe *p, uint32_t tag, uint32_t style, uint32_t hash) {
    if (p->saves < LP_MAX_SAVES) { p->saves++; p->io->save(tag, style, hash, p->table); }
}

void lut_probe_tick(struct lut_probe *p) {
    int cur = 0;
    uint32_t h;
    switch (p->phase) {
    case P_WAIT0:
        if (--p->wait) break;
        p->phase = P_ORIG;
        break;
    case P_ORIG:
        if (!load(p)) { p->phase = P_OFF; break; }
        p->have_style = p->io->get_style(&p->orig_style);
        p->orig_hash = p->last_hash = lp_hash(p->table, LP_BYTES);
        p->io->log("lutor", p->orig_hash, nonzero(p->table), p->have_style ? (uint32_t)p->orig_style : 0xffffu);
        record(p, 0, p->have_style ? (uint32_t)p->orig_style : 0xffffu, p->orig_hash);
        p->phase = (p->have_style && p->nstyles) ? P_SET : P_PASSIVE;
        p->i = 0;
        p->wait = POLL_EVERY;
        break;
    case P_SET:
        p->io->set_style(p->styles[p->i]);
        p->wait = WAIT_STYLE;
        p->phase = P_SETTLE;
        break;
    case P_SETTLE:
        if (--p->wait) break;
        if (!load(p)) { p->phase = P_RESTORE; break; }
        h = lp_hash(p->table, LP_BYTES);
        if (!p->io->get_style(&cur)) cur = -1;
        p->io->log("lutsv", p->i, h, ((h != p->last_hash) << 16) | ((uint32_t)cur & 0xffffu));
        record(p, 1u + p->i, (uint32_t)cur, h);
        p->last_hash = h;
        p->phase = ++p->i < p->nstyles ? P_SET : P_RESTORE;
        break;
    case P_RESTORE:
        p->io->set_style(p->orig_style);
        p->wait = WAIT_BACK;
        p->phase = P_RSETTLE;
        break;
    case P_RSETTLE:
        if (--p->wait) break;
        if (load(p)) {
            h = lp_hash(p->table, LP_BYTES);
            if (!p->io->get_style(&cur)) cur = -1;
            p->io->log("lutrs", h, h == p->orig_hash, cur == p->orig_style);
            record(p, 0xfeu, (uint32_t)cur, h);
            p->last_hash = h;
        }
        p->phase = P_PASSIVE;
        p->wait = POLL_EVERY;
        break;
    case P_PASSIVE:
        if (++p->heartbeat >= HEARTBEAT) { p->heartbeat = 0; p->io->log("luthb", p->last_hash, p->polls, p->changes); }
        if (--p->wait) break;
        p->wait = POLL_EVERY;
        if (!p->io->read_windows(p->table) || !lp_table_ok(p->table)) break;
        p->polls++;
        h = lp_hash(p->table, LP_BYTES);
        if (h != p->last_hash) {
            p->changes++;
            if (!p->io->get_style(&cur)) cur = -1;
            p->io->log("lutch", h, nonzero(p->table), (uint32_t)cur);
            record(p, 0x80u + p->changes, (uint32_t)cur, h);
            p->last_hash = h;
        }
        break;
    default:
        break;
    }
}

void lut_probe_abort(struct lut_probe *p) {
    if (p->phase == P_SET || p->phase == P_SETTLE || p->phase == P_RESTORE || p->phase == P_RSETTLE) {
        if (p->have_style) p->io->set_style(p->orig_style);
        p->io->log("lutab", (uint32_t)p->orig_style, p->phase, 0);
        p->phase = P_PASSIVE;
        p->wait = POLL_EVERY;
    }
}
