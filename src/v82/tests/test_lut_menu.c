/* Host-side check of the menu LUT tables and of adopting one into the keeper state (no script). */
#include <assert.h>
#include <stdio.h>
#include "lut_blind.h"

int main(void) {
    const uint32_t *z = lut_menu_table(0), *w = lut_menu_table(1), *c = lut_menu_table(2);
    const uint32_t *ar = lut_menu_table(3), *f3 = lut_menu_table(4), *k2 = lut_menu_table(5);
    for (unsigned i = 0; i < LB_WORDS; i++) assert(z[i] == 0);
    /* 1=柯达Portra, 2=富士Provia, 4=富士3513, 5=柯达2383：均来自实测 .cube 纯色度转换（ΔY=0 零横纹） */
    const uint32_t *films[4] = { w, c, f3, k2 };
    for (unsigned f = 0; f < 4; f++) {
        assert(films[f] != z && lut_custom_valid(films[f], 405));
        unsigned nz = 0;
        for (unsigned i = 0; i < LB_WORDS; i++) {
            assert((films[f][i] >> 16) == 0);   /* 纯色度 ΔY == 0 */
            if (films[f][i] != 0) nz++;
        }
        assert(nz > 100);
    }
    assert(w[48] != c[48] && f3[48] != k2[48] && w[48] != f3[48]);
    assert(ar != z && lut_custom_valid(ar, 405));
    uint32_t am = ar[37];   /* 中性灰 (Y=128, Cb=0, Cr=0) 的槽位 */
    int a_dy = (int)(((am >> 16) & 0x3f) - ((am >> 16) & 0x40));
    int a_dcb = (int)(((am >> 8) & 0x3f) - ((am >> 8) & 0x40));
    int a_dcr = (int)((am & 0x3f) - (am & 0x40));
    assert(a_dy < -30 && a_dcb < -30 && a_dcr > 40);   /* 星空暗红：压暗、去蓝、强红 */
    assert(lut_menu_table(6) == z && lut_menu_table(99) == z);  /* unknown/custom option = neutral */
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
