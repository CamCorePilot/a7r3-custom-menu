/* Host-side check of the menu LUT tables and of adopting one into the keeper state (no script). */
#include <assert.h>
#include <stdio.h>
#include "lut_blind.h"

int main(void) {
    const uint32_t *z = lut_menu_table(0), *w = lut_menu_table(1), *c = lut_menu_table(2);
    for (unsigned i = 0; i < LB_WORDS; i++) assert(z[i] == 0);
    assert(w[0] == 0 && w[48] == 0x660cu && w[64] == 0x730fu);   /* the verified warm table */
    assert(c[0] == 0 && c[1] != w[1] && c[48] != w[48]);
    uint32_t c1 = c[1], c48 = c[48];   /* one load per element: zig cc can misread a repeated const load */
    int d_cr = (int)((c1 & 0x3f) - (c1 & 0x40));
    int d_cb = (int)(((c48 >> 8) & 0x3f) - ((c48 >> 8) & 0x40));
    assert(d_cr < 0);   /* cool pulls red down at the red end */
    assert(d_cb > 0);   /* and pushes blue up at the blue end */
    assert(lut_menu_table(3) == z && lut_menu_table(99) == z);  /* unknown option = neutral */
    static struct lut_blind p;
    lut_blind_adopt(&p, w);
    assert(lut_blind_done(&p) && p.tint_table == w && p.tint_valid == 1 && p.step != 0);
    lut_blind_adopt(&p, z);
    assert(lut_blind_done(&p) && p.tint_table == z);
    {   /* imported payload validation */
        static uint32_t bad[405];
        assert(lut_custom_valid(w, 405) && lut_custom_valid(z, 405));
        assert(!lut_custom_valid(w, 404));
        bad[7] = 0x80; assert(!lut_custom_valid(bad, 405));        /* reserved bit 7 */
        bad[7] = 0x01000000u; assert(!lut_custom_valid(bad, 405)); /* reserved top byte */
    }
    printf("lut_menu ok\n");
    return 0;
}
