#include <stdio.h>
#include "timed_bulb.h"

static int fails;
#define CHECK(x) do { if (!(x)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #x); fails++; } } while (0)

int main(void) {
    static const unsigned exp[9] = {0, 45, 60, 90, 120, 180, 240, 300, 600};
    for (unsigned o = 0; o <= 8; o++) CHECK(tb_preset_seconds(o) == exp[o]);
    CHECK(tb_preset_seconds(9) == 0u);   /* custom is not a preset */
    CHECK(tb_preset_seconds(10) == 0u);

    for (unsigned o = 1; o <= 8; o++) CHECK(tb_resolve_seconds(o, 999) == exp[o]);
    CHECK(tb_resolve_seconds(0, 87) == 0u);          /* off */
    CHECK(tb_resolve_seconds(9, 87) == 87u);         /* custom */
    CHECK(tb_resolve_seconds(9, 1) == 1u);
    CHECK(tb_resolve_seconds(9, 600) == 600u);
    CHECK(tb_resolve_seconds(9, 0) == 0u);
    CHECK(tb_resolve_seconds(9, 601) == 0u);

    CHECK(tb_arm_check(0, 87) == 1u);                /* off */
    CHECK(tb_arm_check(10, 87) == 1u);               /* out of table: off */
    CHECK(tb_arm_check(1, 0) == 0u);                 /* preset ignores custom */
    CHECK(tb_arm_check(9, 87) == 0u);
    CHECK(tb_arm_check(9, 0) == 2u);                 /* bad custom seconds */
    CHECK(tb_arm_check(9, 601) == 2u);

    /* 33 档实战自定义秒数表：严格递增、首尾对齐、越界返回 0 */
    CHECK(tb_custom_seconds(0) == 1u);
    CHECK(tb_custom_seconds(TB_CUSTOM_COUNT - 1u) == 600u);
    CHECK(tb_custom_seconds(TB_CUSTOM_COUNT) == 0u);
    for (unsigned i = 1; i < TB_CUSTOM_COUNT; i++) CHECK(tb_custom_seconds(i) > tb_custom_seconds(i - 1u));

    printf(fails ? "test_timed_bulb: FAIL %d\n" : "test_timed_bulb: ok\n", fails);
    return fails ? 1 : 0;
}
