/* Host-side check of the editable quick-page table (menu-ui/quick_edit.c). */
#include "quick_edit.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static void no_repeats(void) {
    for (unsigned a = 0; a < V7_QUICK_COUNT; a++) {
        assert(a7_quick_idx[a] < V7_ITEM_COUNT);
        for (unsigned b = a + 1; b < V7_QUICK_COUNT; b++) assert(a7_quick_idx[a] != a7_quick_idx[b]);
    }
}

int main(void) {
    uint8_t buf[QE_BYTES + 4], bad[QE_BYTES];
    uint16_t saved[V7_QUICK_COUNT];

    /* item ids are unique, so a saved table maps back to exactly one item */
    for (unsigned a = 0; a < V7_ITEM_COUNT; a++)
        for (unsigned b = a + 1; b < V7_ITEM_COUNT; b++) assert(v7_item_id[a] != v7_item_id[b]);

    qe_defaults();
    assert(qe_is_default());
    no_repeats();

    /* an item that is not on the page replaces the cell */
    unsigned fresh = 0;
    while (1) { unsigned q; for (q = 0; q < V7_QUICK_COUNT; q++) if (a7_quick_idx[q] == fresh) break; if (q == V7_QUICK_COUNT) break; fresh++; }
    qe_place(4, fresh);
    assert(a7_quick_idx[4] == fresh && !qe_is_default());
    no_repeats();

    /* an item that already sits in another cell swaps with it */
    uint16_t a0 = a7_quick_idx[0], a2 = a7_quick_idx[2];
    qe_place(0, a2);
    assert(a7_quick_idx[0] == a2 && a7_quick_idx[2] == a0);
    no_repeats();
    qe_place(0, a7_quick_idx[0]);   /* onto itself: nothing changes */
    assert(a7_quick_idx[0] == a2);
    qe_place(V7_QUICK_COUNT, 0);    /* out of range: ignored */
    qe_place(0, V7_ITEM_COUNT);
    assert(a7_quick_idx[0] == a2);

    /* save / load round trip */
    assert(qe_encode(buf) == QE_BYTES);
    memcpy(saved, a7_quick_idx, sizeof saved);
    qe_defaults();
    assert(qe_decode(buf, QE_BYTES));
    assert(!memcmp(saved, a7_quick_idx, sizeof saved));

    /* anything damaged is rejected and leaves the table alone */
    memcpy(bad, buf, QE_BYTES); bad[1] ^= 1;                       assert(!qe_decode(bad, QE_BYTES));   /* magic */
    memcpy(bad, buf, QE_BYTES); bad[9] ^= 0x10;                    assert(!qe_decode(bad, QE_BYTES));   /* checksum */
    memcpy(bad, buf, QE_BYTES); bad[QE_BYTES - 1] ^= 0x80;         assert(!qe_decode(bad, QE_BYTES));   /* checksum itself */
    assert(!qe_decode(buf, QE_BYTES - 1));                                                                /* too short */
    assert(!qe_decode(buf, QE_BYTES + 4));                                                                /* too long */
    assert(!memcmp(saved, a7_quick_idx, sizeof saved));
    /* a well-formed file naming an unknown id or a repeated item is rejected too */
    {
        uint8_t t[QE_BYTES];
        uint32_t v, h;
        memcpy(t, buf, QE_BYTES);
        memcpy(t + 4, t + 8, 4);                                   /* cell 0 repeats cell 1's id */
        h = 0x811c9dc5u; for (unsigned i = 0; i < 4u + 4u * V7_QUICK_COUNT; i++) h = (h ^ t[i]) * 0x01000193u;
        for (int k = 0; k < 4; k++) t[4u + 4u * V7_QUICK_COUNT + k] = (uint8_t)(h >> (8 * k));
        assert(!qe_decode(t, QE_BYTES));
        memcpy(t, buf, QE_BYTES);
        v = 0xdeadbeefu;                                           /* an id no item has */
        for (unsigned a = 0; a < V7_ITEM_COUNT; a++) assert(v7_item_id[a] != v);
        for (int k = 0; k < 4; k++) t[4 + k] = (uint8_t)(v >> (8 * k));
        h = 0x811c9dc5u; for (unsigned i = 0; i < 4u + 4u * V7_QUICK_COUNT; i++) h = (h ^ t[i]) * 0x01000193u;
        for (int k = 0; k < 4; k++) t[4u + 4u * V7_QUICK_COUNT + k] = (uint8_t)(h >> (8 * k));
        assert(!qe_decode(t, QE_BYTES));
    }
    assert(!memcmp(saved, a7_quick_idx, sizeof saved));

    printf("quick_edit ok: %u cells, %u bytes per file, %u items\n", (unsigned)V7_QUICK_COUNT, (unsigned)QE_BYTES, (unsigned)V7_ITEM_COUNT);
    return 0;
}
