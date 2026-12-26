#ifndef A7R3_TIMED_BULB_H
#define A7R3_TIMED_BULB_H
#include <stdint.h>
/* Timed BULB option table (menu item 「定时B门」): 0 = off, 1..8 = fixed presets,
 * 9 = custom (seconds come from the 「自定义秒数」 33-step table, 1..600). */
#define TB_OPT_OFF 0u
#define TB_OPT_CUSTOM 9u
#define TB_OPT_COUNT 10u
#define TB_CUSTOM_MIN 1u
#define TB_CUSTOM_MAX 600u
#define TB_CUSTOM_COUNT 33u
unsigned tb_preset_seconds(unsigned opt);                          /* 0 = off/custom (not a fixed preset) */
unsigned tb_custom_seconds(unsigned idx);                          /* 0..32 -> 1..600s; 0 if out of range */
unsigned tb_resolve_seconds(unsigned opt, unsigned custom_seconds); /* 0 = off */
unsigned tb_arm_check(unsigned opt, unsigned custom_seconds);      /* 0 = ok, 1 = off (disarm), 2 = bad seconds */
#endif
