#include "wifi5g.h"

/* 当前全局状态指针：Hook 函数签名由原厂 ABI 固定，无法携带上下文参数 */
static struct w5g_state *g_w5g;

/* FW 3.10 libNetService.so 6 个关键函数入口前 16 字节指纹，不匹配一律拒绝改写 GOT */
static const uint8_t sig_set_go_band[16] = {
    0x02,0x4b,0x80,0xb5,0x7b,0x44,0x00,0xaf,0x18,0x70,0x80,0xbd,0xcd,0x79,0x04,0x00};
static const uint8_t sig_start_go[16] = {
    0xd3, 0x4a, 0x00, 0x23, 0x2d, 0xe9, 0xf0, 0x41,
    0xad, 0xf5, 0xf1, 0x6d, 0x7a, 0x44, 0x02, 0xaf};
static const uint8_t sig_get_go_freq_bk[16] = {
    0x80, 0xb5, 0x82, 0xb0, 0x00, 0xaf, 0xb9, 0x1d,
    0x0c, 0x48, 0x00, 0x23, 0xfb, 0x80, 0x3b, 0x60};
static const uint8_t sig_is_support_ch[16] = {
    0xb0, 0xb5, 0x0c, 0x46, 0x84, 0xb0, 0x10, 0x49,
    0x00, 0xaf, 0x05, 0x46, 0x09, 0x22, 0x38, 0x1d};
static const uint8_t sig_rand_select_freq[16] = {
    0x2d, 0xe9, 0xf0, 0x43, 0xa1, 0xb0, 0x00, 0xaf,
    0x09, 0x22, 0x80, 0x46, 0x0c, 0x46, 0x07, 0xf1};
static const uint8_t sig_ws_go_start[16] = {
    0xf0, 0xb5, 0xad, 0xf5, 0x1f, 0x7d, 0x00, 0xaf,
    0x04, 0x46, 0x0e, 0x46, 0xd9, 0xf7, 0x86, 0xec};

static void w5g_trace(struct w5g_state *st, const char *tag, uint32_t a,
                      uint32_t b, uint32_t c) {
  if (st && st->ops.trace) st->ops.trace(tag, a, b, c);
}

static int sig_match(uintptr_t addr, const uint8_t sig[16]) {
  const volatile uint8_t *p = (const volatile uint8_t *)addr;
  for (unsigned i = 0; i < 16u; i++) {
    if (p[i] != sig[i]) return 0;
  }
  return 1;
}

static uintptr_t default_internal_fn(uintptr_t base, uint32_t off) {
  return base + (uintptr_t)(off | 1u);
}

/* 七个 GOT 槽与对应钩子入口的固定顺序，供写前保存、写入、读回校验、回滚复用 */
static const uint32_t w5g_got_offs[7] = {
    W5G_GOT_BACKUP_READ, W5G_GOT_BACKUP_WRITE, W5G_GOT_SET_GO_BAND,
    W5G_GOT_GET_GO_FREQ_BK, W5G_GOT_IS_SUPPORT_CH, W5G_GOT_RAND_SELECT_FREQ,
    W5G_GOT_WS_GO_START};
static uintptr_t w5g_hook_fns[7];

static void w5g_init_hook_table(void) {
  w5g_hook_fns[0] = (uintptr_t)w5g_hook_backup_read;
  w5g_hook_fns[1] = (uintptr_t)w5g_hook_backup_write;
  w5g_hook_fns[2] = (uintptr_t)w5g_hook_set_go_band;
  w5g_hook_fns[3] = (uintptr_t)w5g_hook_get_go_freq_bk;
  w5g_hook_fns[4] = (uintptr_t)w5g_hook_is_support_ch;
  w5g_hook_fns[5] = (uintptr_t)w5g_hook_rand_select_freq;
  w5g_hook_fns[6] = (uintptr_t)w5g_hook_ws_go_start;
}

/* 原函数入口有效性：非零且不指回任何钩子（自指会造成无限递归） */
static int w5g_orig_ok(uintptr_t fn) {
  if (!fn) return 0;
  for (unsigned i = 0; i < 7u; i++) {
    if (fn == w5g_hook_fns[i]) return 0;
  }
  return 1;
}

void w5g_bind_global(struct w5g_state *st) {
  __atomic_store_n(&g_w5g, st, __ATOMIC_RELEASE);
}

void w5g_init(struct w5g_state *st, const struct w5g_ops *ops) {
  if (!st) return;
  w5g_init_hook_table();
  for (unsigned i = 0; i < sizeof(*st); i++) ((uint8_t *)st)[i] = 0;
  if (ops) st->ops = *ops;
  if (!st->ops.internal_fn) st->ops.internal_fn = default_internal_fn;
  w5g_bind_global(st);
}

uint32_t w5g_target_ch(uint32_t opt) {
  if (opt == W5G_OPT_CH149) return 149u;
  if (opt == W5G_OPT_CH36) return 36u;
  return 0u;
}

int w5g_target_freq(uint32_t opt) {
  uint32_t ch = w5g_target_ch(opt);
  return ch ? (int)(5000u + ch * 5u) : 0;
}

int w5g_is_5g_channel(uint32_t ch) {
  static const uint8_t chs[9] = {36, 40, 44, 48, 149, 153, 157, 161, 165};
  for (unsigned i = 0; i < sizeof(chs); i++) {
    if (ch == chs[i]) return 1;
  }
  return 0;
}

int w5g_verify_signatures(uintptr_t base) {
  if (!base) return 0;
  return sig_match(base + W5G_OFF_SET_GO_BAND, sig_set_go_band) &&
         sig_match(base + W5G_OFF_START_GO, sig_start_go) &&
         sig_match(base + W5G_OFF_GET_GO_FREQ_BK, sig_get_go_freq_bk) &&
         sig_match(base + W5G_OFF_IS_SUPPORT_CH, sig_is_support_ch) &&
         sig_match(base + W5G_OFF_RAND_SELECT_FREQ, sig_rand_select_freq) &&
         sig_match(base + W5G_OFF_WS_GO_START, sig_ws_go_start);
}

static uint32_t active_opt(void) {
  struct w5g_state *st = __atomic_load_n(&g_w5g, __ATOMIC_ACQUIRE);
  if (!st || !__atomic_load_n(&st->installed, __ATOMIC_ACQUIRE)) return W5G_OPT_AUTO;
  return __atomic_load_n(&st->opt, __ATOMIC_ACQUIRE);
}

void w5g_set_opt(struct w5g_state *st, uint32_t opt) {
  if (!st) return;
  if (opt > W5G_OPT_CH36) opt = W5G_OPT_AUTO;
  __atomic_store_n(&st->opt, opt, __ATOMIC_RELEASE);
  /* 每次启用先复核模块身份与槽内容：库被替换/重载时复位 installed，走下方重装 */
  if (st->installed) (void)w5g_revalidate(st);
  w5g_trace(st, "w5opt", opt, (uint32_t)w5g_target_freq(opt), st->installed);
  if (opt != W5G_OPT_AUTO && !st->installed) {
    (void)w5g_try_install(st);
  }
}

static void got_write(uintptr_t base, uint32_t off, uintptr_t fn) {
#if __SIZEOF_POINTER__ == 4
  __atomic_store_n((uintptr_t *)(base + off), fn, __ATOMIC_RELEASE);
#else
  /* 宿主 64 位单测中 ARM32 的 4 字节对齐 GOT 偏移可能未按 8 字节对齐 */
  __builtin_memcpy((void *)(base + off), &fn, sizeof(fn));
#endif
}

static uintptr_t got_read(uintptr_t base, uint32_t off) {
#if __SIZEOF_POINTER__ == 4
  return __atomic_load_n((const uintptr_t *)(base + off), __ATOMIC_ACQUIRE);
#else
  uintptr_t fn = 0;
  __builtin_memcpy(&fn, (const void *)(base + off), sizeof(fn));
  return fn;
#endif
}

static int equal_name(const char *a, const char *b) {
  while (*a && *a == *b) { ++a; ++b; }
  return *a == *b;
}

/* Exact Thumb symbol values in the FW 3.10 libbackup.so dynamic symbol table. */
int w5g_backup_entry_ok(const char *module, uintptr_t base, uintptr_t entry,
                        const char *symbol) {
  if (!module || !symbol || !base || entry <= base || (base & 0xfffu)) return 0;
  const char *leaf = module;
  for (const char *p = module; *p; ++p) if (*p == '/') leaf = p + 1;
  if (!equal_name(leaf, "libbackup.so")) return 0;
  if (equal_name(symbol, "Backup_read")) return entry - base == 0x1205u;
  if (equal_name(symbol, "Backup_write")) return entry - base == 0x1359u;
  return 0;
}

/* Never use a JUMP_SLOT as a function pointer: it may still point at PLT0. */
static uintptr_t resolve_ext_orig(struct w5g_state *st, const char *name,
                                  uintptr_t base) {
  if (!st->ops.resolve_sym) return 0;
  uintptr_t fn = (uintptr_t)st->ops.resolve_sym(name);
  uintptr_t pc = fn & ~(uintptr_t)1;
  if (pc < 0x10000u || pc - base < 0xb0cb8u) return 0;
  return w5g_orig_ok(fn) ? fn : 0;
}

int w5g_revalidate(struct w5g_state *st) {
  if (!st) return 0;
  if (!st->installed) return 0;
  int ok = 1;
  uintptr_t base = st->ops.find_base ? st->ops.find_base() : 0;
  if (base != st->base || !w5g_verify_signatures(base)) ok = 0;
  if (ok) {
    /* 同址重载可能清空/改写槽：七槽必须仍全部指向钩子 */
    for (unsigned i = 0; i < 7u; i++) {
      if (got_read(base, w5g_got_offs[i]) != w5g_hook_fns[i]) {
        ok = 0;
        break;
      }
    }
  }
  if (!ok) {
    __atomic_store_n(&st->installed, 0u, __ATOMIC_RELEASE);
    st->base = 0;
    st->status = W5G_ST_MISSING;
    w5g_trace(st, "w5inv", (uint32_t)base, 0, 0);
    return 0;
  }
  return 1;
}

uint32_t w5g_try_install(struct w5g_state *st) {
  if (!st) return W5G_ST_MISSING;
  uint32_t expect = 0u;
  /* 防重入：钩子可能来自网络线程，安装期间另一线程进入直接返回当前状态 */
  if (!__atomic_compare_exchange_n(&st->busy, &expect, 1u, 0,
                                   __ATOMIC_ACQ_REL, __ATOMIC_ACQUIRE)) {
    return W5G_ST_MISSING;
  }
  if (st->installed && w5g_revalidate(st)) {
    __atomic_store_n(&st->busy, 0u, __ATOMIC_RELEASE);
    return W5G_ST_OK;
  }
  if (!st->ops.find_base) {
    st->status = W5G_ST_MISSING;
    goto out;
  }
  uintptr_t base = st->ops.find_base();
  if (!base) {
    st->status = W5G_ST_MISSING;
    goto out;
  }
  if (!w5g_verify_signatures(base)) {
    st->status = W5G_ST_BAD_SIG;
    w5g_trace(st, "w5err", W5G_ST_BAD_SIG, (uint32_t)base, 0);
    goto out;
  }

  /* 先解析并校验全部七个原函数入口，任何一项为零/自指都拒绝安装：
   * 此时不保护内存、不写任何槽，原厂路径保持完整，自动模式不受影响。 */
  struct w5g_orig cand;
  cand.set_go_band = (int (*)(uint32_t))st->ops.internal_fn(base, W5G_OFF_SET_GO_BAND);
  cand.get_go_freq_bk = (int (*)(void))st->ops.internal_fn(base, W5G_OFF_GET_GO_FREQ_BK);
  cand.is_support_ch = (int (*)(uint32_t, uint32_t))st->ops.internal_fn(base, W5G_OFF_IS_SUPPORT_CH);
  cand.rand_select_freq = (int (*)(uint32_t, uint32_t))st->ops.internal_fn(base, W5G_OFF_RAND_SELECT_FREQ);
  cand.ws_go_start = (int (*)(const char *, int))st->ops.internal_fn(base, W5G_OFF_WS_GO_START);
  cand.backup_read = (int (*)(uint32_t, void *))resolve_ext_orig(st, "Backup_read", base);
  cand.backup_write = (int (*)(uint32_t, uint32_t, const void *))resolve_ext_orig(st, "Backup_write", base);
  if (!w5g_orig_ok((uintptr_t)cand.backup_read) ||
      !w5g_orig_ok((uintptr_t)cand.backup_write) ||
      !w5g_orig_ok((uintptr_t)cand.set_go_band) ||
      !w5g_orig_ok((uintptr_t)cand.get_go_freq_bk) ||
      !w5g_orig_ok((uintptr_t)cand.is_support_ch) ||
      !w5g_orig_ok((uintptr_t)cand.rand_select_freq) ||
      !w5g_orig_ok((uintptr_t)cand.ws_go_start)) {
    st->status = W5G_ST_BAD_ORIG;
    w5g_trace(st, "w5err", W5G_ST_BAD_ORIG, (uint32_t)base, 0);
    goto out;
  }

  if (st->ops.protect_rw &&
      st->ops.protect_rw(base + W5G_GOT_PAGE_OFF, W5G_GOT_PAGE_LEN) != 0) {
    st->status = W5G_ST_BAD_PROT;
    w5g_trace(st, "w5err", W5G_ST_BAD_PROT, (uint32_t)base, 0);
    goto out;
  }

  /* 保存七槽原值后写入钩子，逐槽读回校验；任一不符立即整体回滚。
   * 单槽原子写不保证七槽整体一致，故以读回校验作为最终判定。 */
  uintptr_t saved[7];
  for (unsigned i = 0; i < 7u; i++) saved[i] = got_read(base, w5g_got_offs[i]);
  /* While publishing slots, callbacks must forward to validated originals. */
  __atomic_store_n(&st->orig.backup_read, cand.backup_read, __ATOMIC_RELEASE);
  __atomic_store_n(&st->orig.backup_write, cand.backup_write, __ATOMIC_RELEASE);
  __atomic_store_n(&st->orig.set_go_band, cand.set_go_band, __ATOMIC_RELEASE);
  __atomic_store_n(&st->orig.get_go_freq_bk, cand.get_go_freq_bk, __ATOMIC_RELEASE);
  __atomic_store_n(&st->orig.is_support_ch, cand.is_support_ch, __ATOMIC_RELEASE);
  __atomic_store_n(&st->orig.rand_select_freq, cand.rand_select_freq, __ATOMIC_RELEASE);
  __atomic_store_n(&st->orig.ws_go_start, cand.ws_go_start, __ATOMIC_RELEASE);
  int wfail = 0;
  for (unsigned i = 0; i < 7u && !wfail; i++) {
    got_write(base, w5g_got_offs[i], w5g_hook_fns[i]);
    if (st->ops.write_hook && st->ops.write_hook(i, w5g_hook_fns[i]) != 0) wfail = 1;
    if (got_read(base, w5g_got_offs[i]) != w5g_hook_fns[i]) wfail = 1;
  }
  for (unsigned i = 0; i < 7u && !wfail; i++)
    if (got_read(base, w5g_got_offs[i]) != w5g_hook_fns[i]) wfail = 1;
  if (wfail) {
    for (unsigned i = 0; i < 7u; i++) got_write(base, w5g_got_offs[i], saved[i]);
    st->status = W5G_ST_WRITE_FAIL;
    w5g_trace(st, "w5err", W5G_ST_WRITE_FAIL, (uint32_t)base, 0);
    goto out;
  }

  st->base = base;
  __atomic_store_n(&st->installed, 1u, __ATOMIC_RELEASE);
  st->status = W5G_ST_OK;
  w5g_trace(st, "w5ins", (uint32_t)base, st->opt,
            (uint32_t)(uintptr_t)st->orig.backup_read);
out:
  __atomic_store_n(&st->busy, 0u, __ATOMIC_RELEASE);
  return st->status;
}

int w5g_hook_backup_read(uint32_t id, void *buf) {
  struct w5g_state *st = __atomic_load_n(&g_w5g, __ATOMIC_ACQUIRE);
  uint32_t opt = active_opt();
  if (opt != W5G_OPT_AUTO && id == W5G_BKID_GO_CH) {
    if (!buf) return -1;
    uint8_t *p = (uint8_t *)buf;
    p[0] = 2u;
    p[1] = (uint8_t)w5g_target_ch(opt);
    w5g_trace(st, "w5bkr", opt, p[1], 2u);
    return 2;
  }
  __typeof__(st->orig.backup_read) orig = st ? __atomic_load_n(&st->orig.backup_read, __ATOMIC_ACQUIRE) : 0;
  return orig ? orig(id, buf) : -1;
}

int w5g_hook_backup_write(uint32_t sub, uint32_t id, const void *buf) {
  struct w5g_state *st = __atomic_load_n(&g_w5g, __ATOMIC_ACQUIRE);
  uint32_t opt = active_opt();
  /* 强制 5GHz 期间吞掉 0x013e0022 的写回，保持零 Flash/Backup 修改 */
  if (opt != W5G_OPT_AUTO && id == W5G_BKID_GO_CH) {
    w5g_trace(st, "w5bkw", opt, sub, id);
    return 2;
  }
  __typeof__(st->orig.backup_write) orig = st ? __atomic_load_n(&st->orig.backup_write, __ATOMIC_ACQUIRE) : 0;
  return orig ? orig(sub, id, buf) : -1;
}

int w5g_hook_set_go_band(uint32_t band) {
  struct w5g_state *st = __atomic_load_n(&g_w5g, __ATOMIC_ACQUIRE);
  uint32_t opt = active_opt();
  uint32_t next = (opt != W5G_OPT_AUTO) ? 2u : band;
  __typeof__(st->orig.set_go_band) orig = st ? __atomic_load_n(&st->orig.set_go_band, __ATOMIC_ACQUIRE) : 0;
  return orig ? orig(next) : 0;
}

int w5g_hook_get_go_freq_bk(void) {
  struct w5g_state *st = __atomic_load_n(&g_w5g, __ATOMIC_ACQUIRE);
  uint32_t opt = active_opt();
  if (opt != W5G_OPT_AUTO) {
    int freq = w5g_target_freq(opt);
    w5g_trace(st, "w5frq", opt, (uint32_t)freq, 0);
    return freq;
  }
  __typeof__(st->orig.get_go_freq_bk) orig = st ? __atomic_load_n(&st->orig.get_go_freq_bk, __ATOMIC_ACQUIRE) : 0;
  return orig ? orig() : -1;
}

int w5g_hook_is_support_ch(uint32_t band, uint32_t ch) {
  struct w5g_state *st = __atomic_load_n(&g_w5g, __ATOMIC_ACQUIRE);
  uint32_t opt = active_opt();
  uint32_t eff_band = (opt != W5G_OPT_AUTO && w5g_is_5g_channel(ch)) ? 2u : band;
  __typeof__(st->orig.is_support_ch) orig = st ? __atomic_load_n(&st->orig.is_support_ch, __ATOMIC_ACQUIRE) : 0;
  return orig ? orig(eff_band, ch)
                                        : (eff_band == 2u && w5g_is_5g_channel(ch));
}

int w5g_hook_rand_select_freq(uint32_t power_mode, uint32_t band) {
  struct w5g_state *st = __atomic_load_n(&g_w5g, __ATOMIC_ACQUIRE);
  uint32_t opt = active_opt();
  if (opt != W5G_OPT_AUTO) {
    return w5g_target_freq(opt);
  }
  __typeof__(st->orig.rand_select_freq) orig = st ? __atomic_load_n(&st->orig.rand_select_freq, __ATOMIC_ACQUIRE) : 0;
  return orig ? orig(power_mode, band) : -1;
}

int w5g_hook_ws_go_start(const char *ifname, int freq) {
  struct w5g_state *st = __atomic_load_n(&g_w5g, __ATOMIC_ACQUIRE);
  uint32_t opt = active_opt();
  int eff_freq = (opt != W5G_OPT_AUTO) ? w5g_target_freq(opt) : freq;
  w5g_trace(st, "w5go", opt, (uint32_t)freq, (uint32_t)eff_freq);
  __typeof__(st->orig.ws_go_start) orig = st ? __atomic_load_n(&st->orig.ws_go_start, __ATOMIC_ACQUIRE) : 0;
  return orig ? orig(ifname, eff_freq) : -1;
}
