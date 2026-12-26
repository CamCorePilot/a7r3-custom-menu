/* 宿主单元测试：校验 wifi5g 纯 RAM Hook 模块的全部选项、指纹校验与边界条件 */
#include "wifi5g.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static uint8_t *g_fake_lib;
static int g_protect_rc;
static int g_protect_calls;
static uintptr_t g_last_prot_addr;
static uint32_t g_last_prot_len;
static int g_trace_calls;

static int g_bk_read_calls;
static int g_bk_write_calls;
static int g_set_band_last;
static int g_is_sup_last_band;
static int g_is_sup_last_ch;
static int g_rand_calls;
static int g_ws_go_last_freq;
static const char *g_ws_go_last_if;

static int fake_backup_read(uint32_t id, void *buf) {
    g_bk_read_calls++;
    if (id == 0x013e0001u && buf) {
        uint8_t *p = (uint8_t *)buf;
        p[0] = 0x5au;
        p[1] = 0xa5u;
        return 2;
    }
    if (id == W5G_BKID_GO_CH && buf) {
        uint8_t *p = (uint8_t *)buf;
        p[0] = 1u;
        p[1] = 6u;
        return 2;
    }
    return -1;
}

static int fake_backup_write(uint32_t sub, uint32_t id, const void *buf) {
    (void)sub;
    (void)id;
    (void)buf;
    g_bk_write_calls++;
    return 2;
}

static int fake_set_go_band(uint32_t band) {
    g_set_band_last = (int)band;
    return 0;
}

static int fake_get_go_freq_bk(void) { return 2437; }

static int fake_is_support_ch(uint32_t band, uint32_t ch) {
    g_is_sup_last_band = (int)band;
    g_is_sup_last_ch = (int)ch;
    if (band == 1u) return (ch >= 1u && ch <= 13u);
    return w5g_is_5g_channel(ch);
}

static int fake_rand_select_freq(uint32_t power_mode, uint32_t band) {
    (void)power_mode;
    (void)band;
    g_rand_calls++;
    return 2412;
}

static int fake_ws_go_start(const char *ifname, int freq) {
    g_ws_go_last_if = ifname;
    g_ws_go_last_freq = freq;
    return 0;
}

static uintptr_t fake_find_base(void) { return (uintptr_t)g_fake_lib; }

static int fake_protect_rw(uintptr_t addr, uint32_t len) {
    g_protect_calls++;
    g_last_prot_addr = addr;
    g_last_prot_len = len;
    return g_protect_rc;
}

static void *fake_resolve_sym(const char *name) {
    if (strcmp(name, "Backup_read") == 0) return (void *)(uintptr_t)fake_backup_read;
    if (strcmp(name, "Backup_write") == 0) return (void *)(uintptr_t)fake_backup_write;
    return NULL;
}

static uintptr_t fake_internal_fn(uintptr_t base, uint32_t off) {
    (void)base;
    switch (off) {
        case W5G_OFF_SET_GO_BAND:      return (uintptr_t)fake_set_go_band;
        case W5G_OFF_GET_GO_FREQ_BK:   return (uintptr_t)fake_get_go_freq_bk;
        case W5G_OFF_IS_SUPPORT_CH:    return (uintptr_t)fake_is_support_ch;
        case W5G_OFF_RAND_SELECT_FREQ: return (uintptr_t)fake_rand_select_freq;
        case W5G_OFF_WS_GO_START:      return (uintptr_t)fake_ws_go_start;
        default:                       return 0;
    }
}

static void fake_trace(const char *tag, uint32_t a, uint32_t b, uint32_t c) {
    (void)tag; (void)a; (void)b; (void)c;
    g_trace_calls++;
}

/* 写失败注入：write_hook 在指定槽号返回非零 */
static int g_wh_fail_idx = -1;
static int w5g_write_hook(uint32_t idx, uintptr_t val) {
    (void)val;
    return (int)idx == g_wh_fail_idx ? -1 : 0;
}
static void *bad_write(const char *name) {
    if (strcmp(name,"Backup_write")==0) return g_fake_lib + 0x46ca1;
    return fake_resolve_sym(name);
}
static void *self_read(const char *name) {
    if (strcmp(name,"Backup_read")==0) return (void *)(uintptr_t)w5g_hook_backup_read;
    return fake_resolve_sym(name);
}
static int during_install(uint32_t idx,uintptr_t val) {
    (void)val;
    uint8_t b[2]={0};
    assert(w5g_hook_backup_read(W5G_BKID_GO_CH,b)==2 && b[0]==1 && b[1]==6);
    if(idx==6) memset(g_fake_lib + W5G_GOT_BACKUP_READ,0,sizeof(uintptr_t));
    return 0;
}
static void *null_resolve(const char *name) { (void)name; return NULL; }
static uintptr_t zero_internal(uintptr_t base, uint32_t off) { (void)base; (void)off; return 0; }
static const uint32_t w5g_test_got_offs[7] = {
    W5G_GOT_BACKUP_READ, W5G_GOT_BACKUP_WRITE, W5G_GOT_SET_GO_BAND,
    W5G_GOT_GET_GO_FREQ_BK, W5G_GOT_IS_SUPPORT_CH, W5G_GOT_RAND_SELECT_FREQ,
    W5G_GOT_WS_GO_START};

static void fill_valid_sigs(uint8_t *img) {
    static const uint8_t s1[16] = {0xd3,0x4a,0x00,0x23,0x2d,0xe9,0xf0,0x41,0xad,0xf5,0xf1,0x6d,0x7a,0x44,0x02,0xaf};
    static const uint8_t s2[16] = {0x80,0xb5,0x82,0xb0,0x00,0xaf,0xb9,0x1d,0x0c,0x48,0x00,0x23,0xfb,0x80,0x3b,0x60};
    static const uint8_t s3[16] = {0xb0,0xb5,0x0c,0x46,0x84,0xb0,0x10,0x49,0x00,0xaf,0x05,0x46,0x09,0x22,0x38,0x1d};
    static const uint8_t s4[16] = {0x2d,0xe9,0xf0,0x43,0xa1,0xb0,0x00,0xaf,0x09,0x22,0x80,0x46,0x0c,0x46,0x07,0xf1};
    static const uint8_t s5[16] = {0xf0,0xb5,0xad,0xf5,0x1f,0x7d,0x00,0xaf,0x04,0x46,0x0e,0x46,0xd9,0xf7,0x86,0xec};
    static const uint8_t band[16]={0x02,0x4b,0x80,0xb5,0x7b,0x44,0x00,0xaf,0x18,0x70,0x80,0xbd,0xcd,0x79,0x04,0x00};
    memcpy(img + W5G_OFF_SET_GO_BAND,band,16);
    memcpy(img + W5G_OFF_START_GO, s1, 16);
    memcpy(img + W5G_OFF_GET_GO_FREQ_BK, s2, 16);
    memcpy(img + W5G_OFF_IS_SUPPORT_CH, s3, 16);
    memcpy(img + W5G_OFF_RAND_SELECT_FREQ, s4, 16);
    memcpy(img + W5G_OFF_WS_GO_START, s5, 16);
}

static uintptr_t read_slot(const uint8_t *img, uint32_t off) {
    uintptr_t v = 0;
    memcpy(&v, img + off, sizeof(v));
    return v;
}

static void reset_counters(void) {
    g_protect_rc = 0; g_protect_calls = 0; g_trace_calls = 0;
    g_bk_read_calls = 0; g_bk_write_calls = 0;
    g_set_band_last = -1; g_is_sup_last_band = -1; g_is_sup_last_ch = -1;
    g_rand_calls = 0; g_ws_go_last_freq = -1; g_ws_go_last_if = NULL;
}

int main(void) {
    assert(w5g_target_ch(W5G_OPT_AUTO) == 0u);
    assert(w5g_target_ch(W5G_OPT_CH149) == 149u);
    assert(w5g_target_ch(W5G_OPT_CH36) == 36u);
    assert(w5g_target_freq(W5G_OPT_AUTO) == 0);
    assert(w5g_target_freq(W5G_OPT_CH149) == 5745);
    assert(w5g_target_freq(W5G_OPT_CH36) == 5180);
    assert(w5g_is_5g_channel(36) && w5g_is_5g_channel(149) && w5g_is_5g_channel(165));
    assert(!w5g_is_5g_channel(1) && !w5g_is_5g_channel(13) && !w5g_is_5g_channel(100));

    uint8_t *img = (uint8_t *)calloc(1, 0x0b0000);
    assert(img != NULL);

    struct w5g_ops ops = {
        fake_find_base, fake_protect_rw, fake_resolve_sym, fake_trace, fake_internal_fn
    };
    struct w5g_state st;

    /* 1. 未加载 libNetService.so 时幂等安全 */
    g_fake_lib = NULL;
    reset_counters();
    w5g_init(&st, &ops);
    assert(w5g_try_install(&st) == W5G_ST_MISSING);
    assert(!st.installed && g_protect_calls == 0);

    /* 2. 指纹破坏 1 字节必须拒绝写入 GOT */
    fill_valid_sigs(img);
    img[W5G_OFF_WS_GO_START + 7] ^= 0xffu;
    g_fake_lib = img;
    reset_counters();
    w5g_init(&st, &ops);
    assert(w5g_try_install(&st) == W5G_ST_BAD_SIG);
    assert(!st.installed && g_protect_calls == 0);

    /* 3. mprotect 失败必须拒绝写入 GOT */
    fill_valid_sigs(img);
    reset_counters();
    g_protect_rc = -1;
    w5g_init(&st, &ops);
    assert(w5g_try_install(&st) == W5G_ST_BAD_PROT);
    assert(!st.installed && g_protect_calls == 1);

    /* 4. 正常安装并校验 7 个 GOT 槽全部写入 */
    reset_counters();
    w5g_init(&st, &ops);
    w5g_set_opt(&st, W5G_OPT_CH149);
    assert(st.installed && st.status == W5G_ST_OK);
    assert(g_protect_calls == 1);
    assert(g_last_prot_addr == (uintptr_t)(img + W5G_GOT_PAGE_OFF));
    assert(g_last_prot_len == W5G_GOT_PAGE_LEN);
    assert(read_slot(img, W5G_GOT_BACKUP_READ) == (uintptr_t)w5g_hook_backup_read);
    assert(read_slot(img, W5G_GOT_BACKUP_WRITE) == (uintptr_t)w5g_hook_backup_write);
    assert(read_slot(img, W5G_GOT_SET_GO_BAND) == (uintptr_t)w5g_hook_set_go_band);
    assert(read_slot(img, W5G_GOT_GET_GO_FREQ_BK) == (uintptr_t)w5g_hook_get_go_freq_bk);
    assert(read_slot(img, W5G_GOT_IS_SUPPORT_CH) == (uintptr_t)w5g_hook_is_support_ch);
    assert(read_slot(img, W5G_GOT_RAND_SELECT_FREQ) == (uintptr_t)w5g_hook_rand_select_freq);
    assert(read_slot(img, W5G_GOT_WS_GO_START) == (uintptr_t)w5g_hook_ws_go_start);

    /* 重复安装应幂等跳过 */
    assert(w5g_try_install(&st) == W5G_ST_OK && g_protect_calls == 1);

    /* 5. CH149 模式下全链路行为 */
    uint8_t buf[2] = {0, 0};
    assert(w5g_hook_backup_read(W5G_BKID_GO_CH, buf) == 2 && buf[0] == 2 && buf[1] == 149);
    assert(w5g_hook_backup_read(W5G_BKID_GO_CH, NULL) == -1);
    assert(g_bk_read_calls == 0);
    assert(w5g_hook_backup_read(0x013e0001u, buf) == 2 && buf[0] == 0x5a && buf[1] == 0xa5 && g_bk_read_calls == 1);
    assert(w5g_hook_backup_write(0x13e, W5G_BKID_GO_CH, buf) == 2 && g_bk_write_calls == 0);
    assert(w5g_hook_backup_write(0x13e, 0x013e0001u, buf) == 2 && g_bk_write_calls == 1);
    assert(w5g_hook_set_go_band(1u) == 0 && g_set_band_last == 2);
    assert(w5g_hook_get_go_freq_bk() == 5745);
    assert(w5g_hook_is_support_ch(1u, 149u) == 1 && g_is_sup_last_band == 2 && g_is_sup_last_ch == 149);
    assert(w5g_hook_is_support_ch(1u, 6u) == 1 && g_is_sup_last_band == 1 && g_is_sup_last_ch == 6);
    assert(w5g_hook_rand_select_freq(0u, 1u) == 5745 && g_rand_calls == 0);
    assert(w5g_hook_ws_go_start("p2p0", 2412) == 0 && g_ws_go_last_freq == 5745 && strcmp(g_ws_go_last_if, "p2p0") == 0);

    /* 6. 动态切换至 CH36，无需再次 mprotect */
    w5g_set_opt(&st, W5G_OPT_CH36);
    assert(g_protect_calls == 1);
    assert(w5g_hook_backup_read(W5G_BKID_GO_CH, buf) == 2 && buf[0] == 2 && buf[1] == 36);
    assert(w5g_hook_get_go_freq_bk() == 5180);
    assert(w5g_hook_rand_select_freq(0u, 1u) == 5180);
    assert(w5g_hook_ws_go_start("p2p0", 2437) == 0 && g_ws_go_last_freq == 5180);

    /* 7. 切回自动(0)，全部 Hook 原样透传 */
    w5g_set_opt(&st, W5G_OPT_AUTO);
    assert(w5g_hook_backup_read(W5G_BKID_GO_CH, buf) == 2 && buf[0] == 1 && buf[1] == 6 && g_bk_read_calls == 2);
    assert(w5g_hook_backup_write(0x13e, W5G_BKID_GO_CH, buf) == 2 && g_bk_write_calls == 2);
    assert(w5g_hook_set_go_band(1u) == 0 && g_set_band_last == 1);
    assert(w5g_hook_get_go_freq_bk() == 2437);
    assert(w5g_hook_is_support_ch(1u, 149u) == 0 && g_is_sup_last_band == 1);
    assert(w5g_hook_rand_select_freq(0u, 1u) == 2412 && g_rand_calls == 1);
    assert(w5g_hook_ws_go_start("p2p0", 2437) == 0 && g_ws_go_last_freq == 2437);

    /* 8. 越界 opt 归零为自动 */
    w5g_set_opt(&st, 99u);
    assert(st.opt == W5G_OPT_AUTO);

    /* 9. 外部符号解析失败（dlsym 空且 GOT 全零）必须拒绝安装，不写任何槽、不 protect */
    {
        struct w5g_ops ops_null = {fake_find_base, fake_protect_rw, null_resolve, fake_trace, fake_internal_fn};
        memset(img, 0, 0x0b0000); fill_valid_sigs(img);
        reset_counters();
        w5g_init(&st, &ops_null);
        assert(w5g_try_install(&st) == W5G_ST_BAD_ORIG);
        assert(!st.installed && st.base == 0 && g_protect_calls == 0);
        for (unsigned i = 0; i < 7u; i++) assert(read_slot(img, w5g_test_got_offs[i]) == 0);
    }

    /* 10. 内部函数入口未解析（internal_fn 返回 0）同样拒绝，不写任何槽 */
    {
        struct w5g_ops ops_zi = {fake_find_base, fake_protect_rw, fake_resolve_sym, fake_trace, zero_internal};
        memset(img, 0, 0x0b0000); fill_valid_sigs(img);
        reset_counters();
        w5g_init(&st, &ops_zi);
        assert(w5g_try_install(&st) == W5G_ST_BAD_ORIG);
        assert(!st.installed && g_protect_calls == 0);
        for (unsigned i = 0; i < 7u; i++) assert(read_slot(img, w5g_test_got_offs[i]) == 0);
    }

    /* 11. GOT 自指（指回钩子）视为未解析并拒绝，原槽值保持不变 */
    {
        struct w5g_ops ops_self = {fake_find_base, fake_protect_rw, null_resolve, fake_trace, fake_internal_fn};
        memset(img, 0, 0x0b0000); fill_valid_sigs(img);
        uintptr_t hv = (uintptr_t)w5g_hook_backup_read;
        memcpy(img + W5G_GOT_BACKUP_READ, &hv, sizeof hv);
        reset_counters();
        w5g_init(&st, &ops_self);
        assert(w5g_try_install(&st) == W5G_ST_BAD_ORIG);
        assert(!st.installed && g_protect_calls == 0);
        assert(read_slot(img, W5G_GOT_BACKUP_READ) == hv);
    }

    /* 12. 同址重载清槽：revalidate 检出并复位，随后重装恢复七槽 */
    {
        reset_counters();
        w5g_init(&st, &ops);
        assert(w5g_try_install(&st) == W5G_ST_OK && st.installed);
        memset(img + W5G_GOT_BACKUP_READ, 0, 8);
        memset(img + W5G_GOT_WS_GO_START, 0, 8);
        assert(!w5g_revalidate(&st));
        assert(!st.installed && st.base == 0 && st.status == W5G_ST_MISSING);
        reset_counters();
        assert(w5g_try_install(&st) == W5G_ST_OK);
        assert(st.installed && g_protect_calls == 1);
        assert(read_slot(img, W5G_GOT_BACKUP_READ) == (uintptr_t)w5g_hook_backup_read);
        assert(read_slot(img, W5G_GOT_WS_GO_START) == (uintptr_t)w5g_hook_ws_go_start);
    }

    /* 13. 换库（base 改变）：重装指向新基址；库卸载后复位为 MISSING */
    {
        uint8_t *img2 = (uint8_t *)calloc(1, 0x0b0000);
        assert(img2 != NULL);
        fill_valid_sigs(img2);
        g_fake_lib = img2;
        reset_counters();
        assert(w5g_try_install(&st) == W5G_ST_OK);
        assert(st.installed && st.base == (uintptr_t)img2);
        assert(read_slot(img2, W5G_GOT_BACKUP_READ) == (uintptr_t)w5g_hook_backup_read);
        g_fake_lib = img;   /* 换回原库：revalidate 检出 base 变化并重装 */
        reset_counters();
        assert(w5g_try_install(&st) == W5G_ST_OK);
        assert(st.base == (uintptr_t)img);
        g_fake_lib = NULL;  /* 模拟卸载 */
        reset_counters();
        assert(w5g_try_install(&st) == W5G_ST_MISSING);
        assert(!st.installed);
        free(img2);
    }

    /* 14. 写入后校验失败：七槽整体回滚到写前原值，不置 installed */
    {
        struct w5g_ops ops_wh = {fake_find_base, fake_protect_rw, fake_resolve_sym, fake_trace, fake_internal_fn};
        ops_wh.write_hook = w5g_write_hook;
        g_fake_lib = img;
        memset(img, 0, 0x0b0000); fill_valid_sigs(img);
        for (unsigned i = 0; i < 7u; i++) {
            uintptr_t v = 0x11110000u + i;
            memcpy(img + w5g_test_got_offs[i], &v, sizeof v);
        }
        reset_counters();
        g_wh_fail_idx = 3;
        w5g_init(&st, &ops_wh);
        assert(w5g_try_install(&st) == W5G_ST_WRITE_FAIL);
        assert(!st.installed);
        for (unsigned i = 0; i < 7u; i++)
            assert(read_slot(img, w5g_test_got_offs[i]) == 0x11110000u + i);
        g_wh_fail_idx = -1;
        reset_counters();
        assert(w5g_try_install(&st) == W5G_ST_OK);
        assert(read_slot(img, W5G_GOT_BACKUP_READ) == (uintptr_t)w5g_hook_backup_read);
    }

    /* 15. 安装失败后回退自动：钩子在无原函数时安全透传，不误报成功 */
    {
        struct w5g_ops ops_null = {fake_find_base, fake_protect_rw, null_resolve, fake_trace, fake_internal_fn};
        memset(img, 0, 0x0b0000); fill_valid_sigs(img);
        w5g_init(&st, &ops_null);
        assert(w5g_try_install(&st) == W5G_ST_BAD_ORIG);
        w5g_set_opt(&st, W5G_OPT_AUTO);
        assert(st.opt == W5G_OPT_AUTO && !st.installed);
        uint8_t buf2[2] = {0, 0};
        assert(w5g_hook_backup_read(W5G_BKID_GO_CH, buf2) == -1);
        assert(w5g_hook_backup_write(0x13e, W5G_BKID_GO_CH, buf2) == -1);
        assert(w5g_hook_get_go_freq_bk() == -1);
        assert(w5g_hook_rand_select_freq(0u, 1u) == -1);
        assert(w5g_hook_ws_go_start("p2p0", 2412) == -1);
    }

    /* FW 3.10: both unbound slots initially reference .plt at 0x46ca0. */
    for (unsigned j=0;j<4;j++) {
        struct w5g_ops unresolved=ops;
        unresolved.resolve_sym = j==3 ? NULL : null_resolve;
        memset(img,0,0xb0000); fill_valid_sigs(img);
        uintptr_t raw[]={0x46ca0u,(uintptr_t)img+0x46ca0u,
                         (uintptr_t)img+0x46ca1u,(uintptr_t)fake_set_go_band};
        for(unsigned n=0;n<2;n++) memcpy(img+w5g_test_got_offs[n],&raw[j],sizeof(uintptr_t));
        reset_counters();
        w5g_init(&st,&unresolved);
        w5g_set_opt(&st,W5G_OPT_CH36);
        assert(st.status==W5G_ST_BAD_ORIG && !st.installed && !g_protect_calls);
        for(unsigned n=0;n<7;n++) assert(read_slot(img,w5g_test_got_offs[n])==(n<2?raw[j]:0));
    }
    assert(w5g_backup_entry_ok("/usr/lib/libbackup.so",0x100000,0x101205,"Backup_read"));
    assert(w5g_backup_entry_ok("libbackup.so",0x100000,0x101359,"Backup_write"));
    assert(!w5g_backup_entry_ok("libbackup.so.old",0x100000,0x101205,"Backup_read"));
    assert(!w5g_backup_entry_ok("libNetService.so",0x100000,0x146ca0,"Backup_read"));
    assert(!w5g_backup_entry_ok("libbackup.so",0x100000,0x101204,"Backup_read"));
    assert(!w5g_backup_entry_ok("libbackup.so",0x100000,0x101205,"Backup_write"));
    for(int j=0;j<3;++j){
        struct w5g_ops bad=ops;
        memset(img,0,0xb0000);fill_valid_sigs(img);
        if(j==0)bad.resolve_sym=bad_write;
        if(j==1)bad.resolve_sym=self_read;
        if(j==2)img[W5G_OFF_SET_GO_BAND]^=1;
        reset_counters();w5g_init(&st,&bad);
        assert(w5g_try_install(&st)==(j==2?W5G_ST_BAD_SIG:W5G_ST_BAD_ORIG));
        assert(!st.installed && !g_protect_calls);
    }
    memset(img,0,0xb0000);fill_valid_sigs(img);
    ops.write_hook=during_install;
    w5g_init(&st,&ops);w5g_set_opt(&st,W5G_OPT_CH36);
    assert(!st.installed && st.status==W5G_ST_WRITE_FAIL);
    for(unsigned n=0;n<7;n++)assert(read_slot(img,w5g_test_got_offs[n])==0);
    puts("PLT rejection, provider checks, installation passthrough and late slot corruption verified");
    free(img);
    printf("wifi5g ok: missing/bad_sig/bad_prot/install/ch149/ch36/auto/bounds/bad_orig/self_ref/reload/base_swap/rollback/fallback verified\n");
    return 0;
}
