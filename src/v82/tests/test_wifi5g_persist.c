/* 宿主单元测试：wifi5g_persist 正常路径与全部失败路径（内存文件系统 + 故障注入） */
#include "wifi5g_persist.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

#define MAXF 4
#define FAKE_PATH "/setting/a7r_wifi5g_opt"

struct fake_file { int used; char name[64]; uint8_t data[8]; long len; };
static struct fake_file g_fs[MAXF];

static int g_fail_open, g_fail_write, g_write_zero, g_fail_fsync, g_fail_close, g_fail_rename, g_read_override, g_unlink_calls;

static void reset(void) {
  memset(g_fs, 0, sizeof g_fs);
  g_fail_open = g_fail_write = g_write_zero = g_fail_fsync = g_fail_close = g_fail_rename = g_read_override = 0;
  g_unlink_calls = 0;
}

static int fs_find(const char *n) {
  for (int i = 0; i < MAXF; i++) if (g_fs[i].used && !strcmp(g_fs[i].name, n)) return i;
  return -1;
}

static long f_open(const char *path, int flags, int mode) {
  (void)mode;
  if (g_fail_open) return -2;
  int i = fs_find(path);
  if (i < 0) {
    if (!(flags & W5GP_F_CREAT)) return -2;
    for (i = 0; i < MAXF; i++) if (!g_fs[i].used) { g_fs[i].used = 1; g_fs[i].len = 0; snprintf(g_fs[i].name, sizeof g_fs[i].name, "%s", path); break; }
    if (i >= MAXF) return -24;
  }
  if (flags & W5GP_F_TRUNC) g_fs[i].len = 0;
  return i + 10;
}

static long f_read(int fd, void *buf, long len) {
  int i = fd - 10;
  if (i < 0 || i >= MAXF || !g_fs[i].used) return -9;
  if (g_read_override) { ((uint8_t *)buf)[0] = 0xffu; return 1; }
  long n = len < g_fs[i].len ? len : g_fs[i].len;
  memcpy(buf, g_fs[i].data, (size_t)n);
  return n;
}

static long f_write(int fd, const void *buf, long len) {
  int i = fd - 10;
  if (i < 0 || i >= MAXF || !g_fs[i].used) return -9;
  if (g_fail_write) return -5;
  if (g_write_zero) return 0;
  if (g_fs[i].len + len > (long)sizeof g_fs[i].data) return -28;
  memcpy(g_fs[i].data + g_fs[i].len, buf, (size_t)len);
  g_fs[i].len += len;
  return len;
}

static long f_fsync(int fd) { (void)fd; return g_fail_fsync ? -1 : 0; }
static long f_close(int fd) { (void)fd; return g_fail_close ? -1 : 0; }

static long f_rename(const char *from, const char *to) {
  if (g_fail_rename) return -18;
  int a = fs_find(from);
  if (a < 0) return -2;
  int b = fs_find(to);
  if (b < 0) {
    for (b = 0; b < MAXF; b++) if (!g_fs[b].used) break;
    if (b >= MAXF) return -24;
    g_fs[b].used = 1;
    snprintf(g_fs[b].name, sizeof g_fs[b].name, "%s", to);
  }
  char bname[64];
  snprintf(bname, sizeof bname, "%s", g_fs[b].name);
  g_fs[b] = g_fs[a];
  snprintf(g_fs[b].name, sizeof g_fs[b].name, "%s", bname);
  g_fs[a].used = 0;
  return 0;
}

static long f_unlink(const char *path) {
  g_unlink_calls++;
  int i = fs_find(path);
  if (i < 0) return -2;
  g_fs[i].used = 0;
  return 0;
}

static const struct w5gp_ops g_ops = { f_open, f_read, f_write, f_fsync, f_close, f_rename, f_unlink };

static int file_count(void) { int n = 0; for (int i = 0; i < MAXF; i++) if (g_fs[i].used) n++; return n; }
static long file_len(const char *n) { int i = fs_find(n); return i < 0 ? -1 : g_fs[i].len; }
static uint8_t file_byte(const char *n) { int i = fs_find(n); return (i < 0 || !g_fs[i].len) ? 0xffu : g_fs[i].data[0]; }

int main(void) {
  uint32_t v;

  /* 正常路径：三种选项保存后读回一致，无 .tmp 残留 */
  for (uint32_t opt = 0; opt <= 2u; opt++) {
    reset();
    assert(w5gp_save(&g_ops, FAKE_PATH, opt) == W5GP_OK);
    assert(file_len(FAKE_PATH) == 1 && file_byte(FAKE_PATH) == (uint8_t)opt);
    assert(file_len(FAKE_PATH ".tmp") == -1);
    v = 9u;
    assert(w5gp_load(&g_ops, FAKE_PATH, &v) == W5GP_LD_OK && v == opt);
  }

  /* 越界选项与非法参数：拒绝且不写任何文件 */
  reset();
  assert(w5gp_save(&g_ops, FAKE_PATH, 3u) == W5GP_EARG);
  assert(file_count() == 0);
  assert(w5gp_save(&g_ops, NULL, 1u) == W5GP_EARG);
  assert(w5gp_save(NULL, FAKE_PATH, 1u) == W5GP_EARG);

  /* 失败路径：旧文件保留、临时文件清理、返回码正确 */
  struct { int flag; int rc; const char *what; } fails[] = {
    { 1, W5GP_EOPEN,   "open"   },
    { 2, W5GP_EWRITE,  "write"  },
    { 3, W5GP_EWRITE,  "write0" },
    { 4, W5GP_EFSYNC,  "fsync"  },
    { 5, W5GP_ECLOSE,  "close"  },
    { 6, W5GP_ERENAME, "rename" },
  };
  for (unsigned k = 0; k < sizeof fails / sizeof fails[0]; k++) {
    reset();
    assert(w5gp_save(&g_ops, FAKE_PATH, 2u) == W5GP_OK); /* 先建立上次有效值 */
    if (fails[k].flag == 1) g_fail_open = 1;
    if (fails[k].flag == 2) g_fail_write = 1;
    if (fails[k].flag == 3) g_write_zero = 1;
    if (fails[k].flag == 4) g_fail_fsync = 1;
    if (fails[k].flag == 5) g_fail_close = 1;
    if (fails[k].flag == 6) g_fail_rename = 1;
    assert(w5gp_save(&g_ops, FAKE_PATH, 1u) == fails[k].rc);
    assert(file_byte(FAKE_PATH) == 2u);          /* 上次有效值未被破坏 */
    assert(file_len(FAKE_PATH ".tmp") == -1);    /* 临时文件已清理 */
  }

  /* 读回校验失败：rename 成功但内容不一致 */
  reset();
  g_read_override = 1;
  assert(w5gp_save(&g_ops, FAKE_PATH, 1u) == W5GP_EVERIFY);

  /* 加载：缺失/损坏均安全回退 */
  reset();
  v = 9u;
  assert(w5gp_load(&g_ops, FAKE_PATH, &v) == W5GP_LD_MISSING);
  assert(w5gp_save(&g_ops, FAKE_PATH, 1u) == W5GP_OK);
  g_read_override = 1;
  assert(w5gp_load(&g_ops, FAKE_PATH, &v) == W5GP_LD_CORRUPT); /* 短读/错值 */
  reset();
  g_fs[0].used = 1; snprintf(g_fs[0].name, sizeof g_fs[0].name, "%s", FAKE_PATH);
  g_fs[0].data[0] = 7u; g_fs[0].len = 1;
  assert(w5gp_load(&g_ops, FAKE_PATH, &v) == W5GP_LD_CORRUPT); /* 越界值 */
  g_fs[0].len = 0;
  assert(w5gp_load(&g_ops, FAKE_PATH, &v) == W5GP_LD_CORRUPT); /* 空文件 */

  printf("WIFI5G_PERSIST tests passed: 3 opts roundtrip, 3 arg checks, %zu fail paths, verify, 4 load cases\n",
         sizeof fails / sizeof fails[0]);
  return 0;
}
