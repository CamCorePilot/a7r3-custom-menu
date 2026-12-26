/* LUT_LADDER (emulator colour test): the 9 grey bars of the emulator live view set the table word one at a time.
 * The grey bar i walks the Y axis (Y,Cb,Cr = 0x10+0x10i, 0x80, 0x80); the chroma edges use bar 1: Y=0x20, Cb or Cr = 0x10/0xf0.
 * A word that changes a bar by a known amount tells which byte reaches which axis and where a value 0x60 or 0xa0 lands between the grid points. */
#ifndef A7_LUT_LADDER_H
#define A7_LUT_LADDER_H
#include <stdint.h>
#define LUT_LADDER_N 405u
#define LUT_LADDER_ARMS 11u
extern const uint32_t lut_ladder[LUT_LADDER_ARMS][LUT_LADDER_N];
#endif
