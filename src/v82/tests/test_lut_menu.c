/* Host-side check of the menu LUT tables and of adopting one into the keeper state (no script). */
#include <assert.h>
#include <stdio.h>
#include "lut_blind.h"

int main(void) {
    const uint32_t *z = lut_menu_table(0), *w = lut_menu_table(1), *v = lut_menu_table(3);
    for (unsigned i = 0; i < LB_WORDS; i++) assert(z[i] == 0);
    /* 1=柯达Portra, 2=富士Provia, 3=富士Velvia, 4=富士3513, 5=柯达2383：颜色 + 约七成反差 */
    for (unsigned f = 1; f <= 5; f++) {
        const uint32_t *t = lut_menu_table(f);
        assert(t != z && lut_custom_valid(t, 405));
        unsigned light = 0, colour = 0;
        for (unsigned i = 0; i < LB_WORDS; i++) {
            light += (t[i] >> 16) != 0;
            colour += (t[i] & 0x7f7fu) != 0;
            for (unsigned s = 0; s <= 16; s += 8) assert(((t[i] >> s) & 0x7fu) != 0x40);   /* -64 在相机里会溢出成红线 */
        }
        assert(light > 100 && colour > 100);
        for (unsigned g = 1; g < f; g++) {
            unsigned differ = 0;
            for (unsigned i = 0; i < LB_WORDS; i++) differ += t[i] != lut_menu_table(g)[i];
            assert(differ > 300);
        }
    }
    for (unsigned s = 0; s <= 8; s += 8) assert((((v[37] >> s) + 4) & 0x7fu) <= 8);   /* 中性灰的槽位：Velvia 只加浓颜色，灰色不偏色 */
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
