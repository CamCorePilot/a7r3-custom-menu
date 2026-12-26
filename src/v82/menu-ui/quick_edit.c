#include "quick_edit.h"

uint16_t a7_quick_idx[V7_QUICK_COUNT];

static uint32_t fnv(const uint8_t *p, unsigned n) {
    uint32_t h = 0x811c9dc5u;
    while (n--) h = (h ^ *p++) * 0x01000193u;
    return h;
}
static void put32(uint8_t *p, uint32_t v) { p[0] = (uint8_t)v; p[1] = (uint8_t)(v >> 8); p[2] = (uint8_t)(v >> 16); p[3] = (uint8_t)(v >> 24); }
static uint32_t get32(const uint8_t *p) { return (uint32_t)p[0] | (uint32_t)p[1] << 8 | (uint32_t)p[2] << 16 | (uint32_t)p[3] << 24; }

void qe_defaults(void) {
    for (unsigned q = 0; q < V7_QUICK_COUNT; q++) a7_quick_idx[q] = v7_quick[q].idx;
}

unsigned qe_encode(uint8_t out[QE_BYTES]) {
    const unsigned body = 4u + 4u * V7_QUICK_COUNT;
    out[0] = 'Q'; out[1] = 'K'; out[2] = '0'; out[3] = '1';
    for (unsigned q = 0; q < V7_QUICK_COUNT; q++) put32(out + 4u + 4u * q, v7_item_id[a7_quick_idx[q]]);
    put32(out + body, fnv(out, body));
    return QE_BYTES;
}

int qe_decode(const uint8_t *in, unsigned n) {
    const unsigned body = 4u + 4u * V7_QUICK_COUNT;
    uint16_t t[V7_QUICK_COUNT];
    if (n != QE_BYTES || in[0] != 'Q' || in[1] != 'K' || in[2] != '0' || in[3] != '1' || get32(in + body) != fnv(in, body)) return 0;
    for (unsigned q = 0; q < V7_QUICK_COUNT; q++) {
        uint32_t id = get32(in + 4u + 4u * q);
        unsigned i = 0;
        while (i < V7_ITEM_COUNT && v7_item_id[i] != id) i++;
        if (i == V7_ITEM_COUNT) return 0;
        for (unsigned p = 0; p < q; p++) if (t[p] == i) return 0;
        t[q] = (uint16_t)i;
    }
    for (unsigned q = 0; q < V7_QUICK_COUNT; q++) a7_quick_idx[q] = t[q];
    return 1;
}

void qe_place(unsigned cell, unsigned item) {
    if (cell >= V7_QUICK_COUNT || item >= V7_ITEM_COUNT) return;
    for (unsigned q = 0; q < V7_QUICK_COUNT; q++)
        if (q != cell && a7_quick_idx[q] == item) { a7_quick_idx[q] = a7_quick_idx[cell]; break; }
    a7_quick_idx[cell] = (uint16_t)item;
}

int qe_is_default(void) {
    for (unsigned q = 0; q < V7_QUICK_COUNT; q++) if (a7_quick_idx[q] != v7_quick[q].idx) return 0;
    return 1;
}
