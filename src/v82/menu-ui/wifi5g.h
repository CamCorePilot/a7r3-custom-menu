#ifndef A7_WIFI5G_H
#define A7_WIFI5G_H

#include <stdint.h>

/* 菜单选项与目标频率映射：0=自动(保持原厂行为), 1=CH149(5745 MHz), 2=CH36(5180 MHz) */
#define W5G_OPT_AUTO   0u
#define W5G_OPT_CH149  1u
#define W5G_OPT_CH36   2u

#define W5G_BKID_GO_CH 0x013e0022u

/* FW 3.10 libNetService.so 内部符号与 GOT 偏移（相对加载基址） */
#define W5G_OFF_START_GO          0x05da10u
#define W5G_OFF_IS_SUPPORT_CH     0x063568u
#define W5G_OFF_GET_GO_FREQ_BK    0x0635ecu
#define W5G_OFF_RAND_SELECT_FREQ  0x063678u
#define W5G_OFF_SET_GO_BAND       0x063548u
#define W5G_OFF_WS_GO_START       0x06dd9eu

#define W5G_GOT_BACKUP_READ       0x0a7228u
#define W5G_GOT_RAND_SELECT_FREQ  0x0a7670u
#define W5G_GOT_IS_SUPPORT_CH     0x0a7d8cu
#define W5G_GOT_BACKUP_WRITE      0x0a7fb0u
#define W5G_GOT_GET_GO_FREQ_BK    0x0a8404u
#define W5G_GOT_WS_GO_START       0x0a8ab8u
#define W5G_GOT_SET_GO_BAND       0x0a8e34u

#define W5G_GOT_PAGE_OFF          0x0a7000u
#define W5G_GOT_PAGE_LEN          0x2000u

/* 安装状态码 */
#define W5G_ST_IDLE     0u
#define W5G_ST_OK       1u
#define W5G_ST_MISSING  2u
#define W5G_ST_BAD_SIG  3u
#define W5G_ST_BAD_PROT 4u
#define W5G_ST_BAD_ORIG   5u  /* 原函数入口未解析/自指/为零：拒绝写入任何 GOT 槽 */
#define W5G_ST_WRITE_FAIL 6u  /* 写入后读回校验失败：全部槽已回滚 */

struct w5g_orig {
  int (*backup_read)(uint32_t id, void *buf);
  int (*backup_write)(uint32_t sub, uint32_t id, const void *buf);
  int (*set_go_band)(uint32_t band);
  int (*get_go_freq_bk)(void);
  int (*is_support_ch)(uint32_t band, uint32_t ch);
  int (*rand_select_freq)(uint32_t power_mode, uint32_t band);
  int (*ws_go_start)(const char *ifname, int freq);
};

struct w5g_ops {
  uintptr_t (*find_base)(void);
  int (*protect_rw)(uintptr_t addr, uint32_t len);
  void *(*resolve_sym)(const char *name);
  void (*trace)(const char *tag, uint32_t a, uint32_t b, uint32_t c);
  /* 宿主单测可覆写：非空时替换默认 base + (off | 1u) 的内部函数入口解析 */
  uintptr_t (*internal_fn)(uintptr_t base, uint32_t off);
  /* 宿主单测可注入：每个 GOT 槽写入后回调，返回非零模拟写失败以验证回滚 */
  int (*write_hook)(uint32_t idx, uintptr_t val);
};

struct w5g_state {
  uint32_t opt;
  uint32_t installed;
  uint32_t status;
  uint32_t busy;   /* 安装防重入：钩子可能来自网络线程，安装期间禁止并发进入 */
  uintptr_t base;
  struct w5g_orig orig;
  struct w5g_ops ops;
};

int w5g_backup_entry_ok(const char *module, uintptr_t base, uintptr_t entry,
                        const char *symbol);
void w5g_init(struct w5g_state *st, const struct w5g_ops *ops);
uint32_t w5g_target_ch(uint32_t opt);
int w5g_target_freq(uint32_t opt);
int w5g_is_5g_channel(uint32_t ch);
void w5g_set_opt(struct w5g_state *st, uint32_t opt);
uint32_t w5g_try_install(struct w5g_state *st);
/* 已安装时复核模块身份与七槽内容；库被卸载/重载/同址重载清槽时复位 installed 并返回 0 */
int w5g_revalidate(struct w5g_state *st);
int w5g_verify_signatures(uintptr_t base);

/* Hook 函数导出给单测直接调用验证，也写入 libNetService.so GOT */
int w5g_hook_backup_read(uint32_t id, void *buf);
int w5g_hook_backup_write(uint32_t sub, uint32_t id, const void *buf);
int w5g_hook_set_go_band(uint32_t band);
int w5g_hook_get_go_freq_bk(void);
int w5g_hook_is_support_ch(uint32_t band, uint32_t ch);
int w5g_hook_rand_select_freq(uint32_t power_mode, uint32_t band);
int w5g_hook_ws_go_start(const char *ifname, int freq);

/* 绑定当前全局上下文（供 Hook 回调访问状态） */
void w5g_bind_global(struct w5g_state *st);

#endif
