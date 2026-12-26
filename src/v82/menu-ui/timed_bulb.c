#include "timed_bulb.h"
/* Pure option table for the timed BULB menu item (host-tested; no camera calls). */
static const unsigned tb_presets[8] = {45u, 60u, 90u, 120u, 180u, 240u, 300u, 600u};
/* 33 档摄影实战梯度（5 页翻完）：1-6s 逐秒、8-15s、20-50s 每 5s、1-4.5 分精细、5-10 分整分 */
static const unsigned tb_customs[TB_CUSTOM_COUNT] = {
    1u, 2u, 3u, 4u, 5u, 6u, 8u, 10u, 12u, 15u,
    20u, 25u, 30u, 35u, 40u, 45u, 50u, 60u, 75u, 90u,
    105u, 120u, 150u, 180u, 210u, 240u, 270u, 300u, 360u, 420u,
    480u, 540u, 600u
};

unsigned tb_preset_seconds(unsigned opt) {
 if (opt < 1u || opt > 8u) return 0u;
 return tb_presets[opt - 1u];
}

unsigned tb_custom_seconds(unsigned idx) {
 if (idx >= TB_CUSTOM_COUNT) return 0u;
 return tb_customs[idx];
}

unsigned tb_resolve_seconds(unsigned opt, unsigned custom_seconds) {
 if (opt == TB_OPT_CUSTOM) return (custom_seconds >= TB_CUSTOM_MIN && custom_seconds <= TB_CUSTOM_MAX) ? custom_seconds : 0u;
 return tb_preset_seconds(opt);
}

unsigned tb_arm_check(unsigned opt, unsigned custom_seconds) {
 if (opt == TB_OPT_OFF || opt >= TB_OPT_COUNT) return 1u;
 return tb_resolve_seconds(opt, custom_seconds) ? 0u : 2u;
}
