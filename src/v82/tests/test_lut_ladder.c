/* Host-side check of the ladder table: the rows are stored at slot perm405[logical] (see s0b_ladder_gen2.py),
 * so every arm must touch exactly the grid points it is aimed at, and nothing else, when read back through the permutation. */
#include <stdio.h>
#include "lut_ladder.h"
#include "lut_ladder_perm.inc"   /* perm405: the slot of every logical index */

static uint32_t at(const uint32_t *w, int parity, unsigned y, unsigned cb, unsigned cr) {
    unsigned logical = y * 81u + cb * 9u + cr, slot = parity ? perm405[logical] : logical;
    return w[slot];
}

int main(void) {
    static uint32_t got[11][405];
    static uint32_t want[11][405];
    uint32_t bad = 0;
    for (unsigned a = 0; a < 11; a++) for (unsigned i = 0; i < 405; i++) got[a][i] = lut_ladder[a][i];
    printf("L6 24..26: %x %x %x\n", lut_ladder[6][24], lut_ladder[6][25], lut_ladder[6][26]);
    for (unsigned i = 0; i < 405; i++) {
        unsigned y = i / 81u, cr = i % 9u;
        want[0][i] = 0;
        want[1][i] = 0x7f0000u;                 /* (high,mid,low) = (-1,0,0) */
        want[2][i] = 0x7f00u;
        want[3][i] = 0x7fu;
        want[4][i] = 0x100u;
        want[5][i] = 0x1u;
        want[6][i] = y == 0 ? 0x7f0000u : 0u;
        want[7][i] = cr == 8 ? 0x7f0000u : 0u;
        want[8][i] = 0x101010u;
        want[9][i] = 0x10u;
        want[10][i] = 0x1000u;
    }
    for (int parity = 1; parity < 2; parity++)
        for (unsigned a = 0; a < 11; a++)
            for (unsigned i = 0; i < 405; i++) {
                unsigned y = i / 81u, cb = (i / 9u) % 9u, cr = i % 9u;
                uint32_t w = at(got[a], parity, y, cb, cr);
                if (w != want[a][i]) {
                    printf("arm %u parity %d index %u: got %#x want %#x\n", a, parity, i, w, want[a][i]);
                    bad++;
                }
            }
    printf("lut_ladder %s\n", bad ? "FAIL" : "ok");
    return bad != 0;
}
