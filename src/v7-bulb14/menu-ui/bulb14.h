#ifndef A7R3_BULB14_H
#define A7R3_BULB14_H
#include <stdint.h>
/* B 门 14 位 RAW（菜单第 37 项）的 av-cam 代码窗口补丁。
 * 补丁位置与字节来自社区公开源码 a7r3-ram-extension-menu（GPL-3.0，a7r3_bulb14_data.h）：
 * av-cam.bin +0x345afe 起 96 字节，运行期 VA 0x6390bafe，PA = VA - 0x60000000。
 * 纯逻辑 + 可注入的访存接口，不直接碰设备，可在宿主单测。 */
#define B14_WINDOW 96u
#define B14_VA 0x6390bafeu
#define B14_PA 0x0390bafeu
#define B14_OK 0
#define B14_EIO (-1)      /* open/pread/pwrite 失败或回读不符（已尝试回滚） */
#define B14_EMISMATCH (-2)/* 窗口既不是原版也不是补丁版 */
#define B14_EROLLBACK (-4) /* restoration not confirmed */
#define B14_EARG (-3)
struct b14_ops {
 int (*open)(void);                          /* 0 = ok */
 void (*close)(void);
 int (*pread)(void *, uint32_t, uint32_t);   /* buf, n, pa -> 0 ok */
 int (*pwrite)(const void *, uint32_t, uint32_t);
};
/* 0 原版（关）, 1 已打补丁（开）, B14_EIO 读不到, B14_EMISMATCH 未知状态 */
int b14_state(const struct b14_ops *o);
/* on=1 打补丁, on=0 还原；先校验窗口再动，写后回读，不符则回滚并报 B14_EIO。 */
int b14_set(const struct b14_ops *o, int on);
/* 两份 96 字节窗口（只读；供宿主单测与窗口比对）。 */
const unsigned char *b14_orig_window(void);
const unsigned char *b14_patch_window(void);
#endif
