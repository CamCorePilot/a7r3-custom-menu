#include <stdio.h>
#include <string.h>
#include "bulb14.h"

static unsigned char win[B14_WINDOW];
static int open_rc, read_rc, write_rc, fail_verify, writes;
static int calls, fail_at, fail_back, reads, fail_read, drop_back;
static int cnt_open, cnt_close;
static uint32_t last_pa;

static int m_open(void) { cnt_open++; return open_rc; }
static void m_close(void) { cnt_close++; }
static int m_pread(void *b, uint32_t n, uint32_t pa) {
    if (++reads == fail_read || read_rc) return -1;
    if (pa != B14_PA || n != B14_WINDOW) return -1;
    memcpy(b, win, B14_WINDOW);
    return 0;
}
static int m_pwrite(const void *b, uint32_t n, uint32_t pa) {
    calls++;
    if (calls == fail_at) {
        memcpy(win + (pa - B14_PA), b, 1);
        return -1;
    }
    if (calls == drop_back) return 0;
    if (write_rc || calls == fail_back) return -1;
    if (n != 2 || pa < B14_PA || pa + n > B14_PA + B14_WINDOW) return -1;
    last_pa = pa;
    if (!fail_verify) memcpy(win + (pa - B14_PA), b, n);
    writes++;
    return 0;
}
static const struct b14_ops ops = {m_open, m_close, m_pread, m_pwrite};

static int fails;
#define CHECK(x) do { if (!(x)) { printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #x); fails++; } } while (0)

static void reset(const unsigned char *w) {
    memcpy(win, w, B14_WINDOW);
    open_rc = read_rc = write_rc = fail_verify = 0;
    writes = cnt_open = cnt_close = 0;
    calls = fail_at = fail_back = reads = fail_read = drop_back = 0;
    last_pa = 0;
}

int main(void) {
    const unsigned char *orig = b14_orig_window();
    const unsigned char *patch = b14_patch_window();
    int diff = 0, i;

    /* data sanity: exactly 9 bytes differ, at the 6 halfword offsets */
    for (i = 0; i < (int)B14_WINDOW; i++) if (orig[i] != patch[i]) diff++;
    CHECK(diff == 9);
    CHECK(orig[0] == 0x2a && patch[0] == 0x05);

    /* state on the stock window: off */
    reset(orig);
    CHECK(b14_state(&ops) == 0);
    CHECK(cnt_open == 1 && cnt_close == 1);

    /* enable: 6 halfword writes, window becomes PATCH, readback ok */
    reset(orig);
    CHECK(b14_set(&ops, 1) == B14_OK);
    CHECK(writes == 6);
    CHECK(memcmp(win, patch, B14_WINDOW) == 0);
    CHECK(b14_state(&ops) == 1);

    /* enable again: already patched -> no write */
    writes = 0;
    CHECK(b14_set(&ops, 1) == B14_OK);
    CHECK(writes == 0);

    /* disable: back to ORIG */
    CHECK(b14_set(&ops, 0) == B14_OK);
    CHECK(writes == 6);
    CHECK(memcmp(win, orig, B14_WINDOW) == 0);
    CHECK(b14_state(&ops) == 0);

    /* unknown window: refuse and write nothing */
    reset(orig);
    win[50] ^= 0x40;
    CHECK(b14_state(&ops) == B14_EMISMATCH);
    CHECK(b14_set(&ops, 1) == B14_EMISMATCH);
    CHECK(writes == 0);

    /* verify failure: patch write lands only in the mock's counter -> rollback attempted, EIO */
    reset(orig);
    fail_verify = 1;
    CHECK(b14_set(&ops, 1) == B14_EIO);
    CHECK(writes == 12);          /* 6 patch + 6 rollback */
    fail_verify = 0;

    /* io failures */
    reset(orig);
    open_rc = 1;
    CHECK(b14_state(&ops) == B14_EIO);
    reset(orig);
    read_rc = 1;
    CHECK(b14_set(&ops, 1) == B14_EIO);
    reset(orig);
    write_rc = 1;
    CHECK(b14_set(&ops, 1) == B14_EROLLBACK);
    for (int on=0; on<=1; ++on) {
        const unsigned char *before = on ? orig : patch;
        for (i=1; i<=6; ++i) {
            reset(before); fail_at=i;
            CHECK(b14_set(&ops,on)==B14_EIO);
            CHECK(calls==2*i && !memcmp(win,before,B14_WINDOW));
            CHECK(cnt_close==1 && reads==2);
        }
        reset(before); fail_read=2;
        CHECK(b14_set(&ops,on)==B14_EIO && reads==3);
        CHECK(!memcmp(win,before,B14_WINDOW));
        reset(before); fail_at=4; fail_back=6;
        CHECK(b14_set(&ops,on)==B14_EROLLBACK && calls==8);
        CHECK(b14_state(&ops)==B14_EMISMATCH);
        CHECK(b14_set(&ops,on)==B14_EMISMATCH && calls==8);
        reset(before); fail_at=4; drop_back=6;
        CHECK(b14_set(&ops,on)==B14_EROLLBACK);
        reset(before); fail_at=3; fail_read=2;
        CHECK(b14_set(&ops,on)==B14_EROLLBACK);
    }
    reset(orig);
    CHECK(b14_set(&ops,2)==B14_EARG && !calls);
    /* no ops */
    CHECK(b14_state(0) == B14_EARG);
    CHECK(b14_set(0, 1) == B14_EARG);

    printf(fails ? "test_bulb14: FAIL %d\n" : "test_bulb14: ok\n", fails);
    return fails ? 1 : 0;
}
