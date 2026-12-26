/* Minimal PTP2-over-usbfs client for Android (root). Bypasses UsbManager; same stack as PC libusb.
 * Build: zig cc -target aarch64-linux-musl -static -O2 ptp2_native.c -o ptp2_arm64
 * Run (root): ./ptp2_arm64 <K> <step> <outdir> [af]
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <fcntl.h>
#include <unistd.h>
#include <dirent.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <errno.h>

#define U 'U'
struct ctrl { uint8_t rt; uint8_t r; uint16_t v; uint16_t i; uint16_t l; uint32_t t; void *d; };
struct bulk { unsigned ep; unsigned len; unsigned t; void *d; };
#define IOCTL_CTRL   _IOWR(U, 0, struct ctrl)
#define IOCTL_BULK   _IOWR(U, 2, struct bulk)
#define IOCTL_SETCONF _IOR(U, 5, unsigned)
#define IOCTL_CLAIM  _IOR(U, 15, unsigned)
#define IOCTL_CLEAR  _IOR(U, 21, unsigned)
#define IOCTL_DISCONNECT _IOR(U, 22, unsigned)
#define IOCTL_SUBMITURB _IOR(U, 10, struct urb)
#define IOCTL_REAPURBND _IOR(U, 12, struct urb)
struct urb {
    uint8_t type; uint8_t endpoint; int status; unsigned flags;
    void *buffer; int buffer_length; int actual_length; int start_frame;
    int number_of_packets; int error_count; unsigned signr; void *usercontext;
};
static int fd = -1;
static uint32_t tid = 0;
static int async_bulk(unsigned ep, void *buf, unsigned len, int timeout_ms) {
    struct urb u;
    memset(&u, 0, sizeof u);
    u.type = 3; /* bulk */
    u.endpoint = ep;
    u.buffer = buf;
    u.buffer_length = len;
    if (ioctl(fd, IOCTL_SUBMITURB, &u) < 0) return -1;
    int waited = 0;
    for (;;) {
        struct urb *r = NULL;
        if (ioctl(fd, IOCTL_REAPURBND, &r) == 0 && r) {
            int st = r->status, al = r->actual_length;
            return st == 0 ? al : -1;
        }
        usleep(2000); waited += 2;
        if (waited > timeout_ms) return -1;
    }
}

static int ctrl(uint8_t rt, uint8_t r, uint16_t v, uint16_t i, void *d, uint16_t l, uint32_t t) {
    struct ctrl x = { rt, r, v, i, l, t, d };
    return ioctl(fd, IOCTL_CTRL, &x);
}
static int rd_bulk(void *b, unsigned n);
static void ptp_reset(void) {
    ctrl(0x21, 0x64, 0, 0, NULL, 0, 2000);   /* class Cancel */
    usleep(100000);
    ctrl(0x21, 0x66, 0, 0, NULL, 0, 5000);   /* class Device Reset */
    usleep(100000);
    ctrl(0x02, 0x01, 0, 0x02, NULL, 0, 2000); /* clear halt OUT */
    ctrl(0x02, 0x01, 0, 0x81, NULL, 0, 2000); /* clear halt IN */
    uint8_t drain[512];
    for (;;) { int r = rd_bulk(drain, sizeof drain); if (r <= 0) break; }
    usleep(500000);
}
static int wr_bulk(const void *b, unsigned n) {
    struct bulk x = { 0x02, n, 5000, (void *)b };
    return ioctl(fd, IOCTL_BULK, &x);
}
static int rd_bulk(void *b, unsigned n) {
    struct bulk x = { 0x81, n, 20000, b };
    return ioctl(fd, IOCTL_BULK, &x);
}
static int rd_exact(uint8_t *b, unsigned n) {
    unsigned off = 0;
    while (off < n) {
        int r = rd_bulk(b + off, n - off);
        if (r <= 0) return -1;
        off += r;
    }
    return 0;
}
static void put16(uint8_t *p, uint16_t v) { p[0] = v & 255; p[1] = v >> 8; }
static void put32(uint8_t *p, uint32_t v) { p[0]=v&255; p[1]=(v>>8)&255; p[2]=(v>>16)&255; p[3]=(v>>24)&255; }
static uint16_t get16(const uint8_t *p) { return p[0] | (p[1] << 8); }
static uint32_t get32(const uint8_t *p) { return p[0] | (p[1]<<8) | (p[2]<<16) | ((uint32_t)p[3]<<24); }

/* returns resp code; fills data */
static int op(uint16_t code, const uint32_t *params, int np, const uint8_t *payload, int pl, uint8_t *data, int *dl) {
    uint8_t buf[64];
    tid++;
    put32(buf, 12 + np * 4); put16(buf + 4, 1); put16(buf + 6, code); put32(buf + 8, tid);
    for (int i = 0; i < np; i++) put32(buf + 12 + i * 4, params[i]);
    if (wr_bulk(buf, 12 + np * 4) < 0) { printf("wr errno %d (%s)\n", errno, strerror(errno)); return -1; }
    if (payload) {
        uint8_t h[12];
        put32(h, 12 + pl); put16(h + 4, 2); put16(h + 6, 0); put32(h + 8, tid);
        if (wr_bulk(h, 12) < 0) return -1;
        if (wr_bulk(payload, pl) < 0) return -1;
    }
    *dl = 0;
    for (;;) {
        uint8_t h[12];
        if (rd_exact(h, 12) < 0) return -1;
        uint32_t ln = get32(h); uint16_t t = get16(h + 4); uint16_t rc = get16(h + 6);
        uint32_t body = ln > 12 ? ln - 12 : 0;
        if (t == 2) {
            if (body > 65536) return -1;
            if (rd_exact(data + *dl, body) < 0) return -1;
            *dl += body;
        } else if (t == 3) return rc;
    }
}

static uint8_t big[1 << 20];
static int sfi(void) {
    int dl = 0;
    uint32_t p0 = 0;
    int rc = op(0x9209, &p0, 0, NULL, 0, big, &dl);
    if (rc != 0x2001 || dl < 8) return 0;
    int total = get32(big);
    int i = 8, seen = 0;
    while (i + 6 <= dl && seen <= total) {
        uint16_t prop = get16(big + i), dt = get16(big + i + 2);
        i += 4;
        if (dt == 0 || prop == 0) { i += 4; continue; }
        i += 2;
        int dsz = 1;
        switch (dt & 0xF) { case 3: case 4: dsz=2; break; case 5: case 6: dsz=4; break; case 7: case 8: dsz=8; break; case 9: case 10: dsz=16; break; }
        int val = -1;
        if (dt <= 0x0A) {
            i += dsz;
            uint32_t v = 0;
            for (int k = dsz - 1; k >= 0; k--) v = (v << 8) | big[i + k];
            i += dsz;
            val = (int)v;
        } else if (dt == 0xFFFF) { int n = big[i]; i += 1 + n * 2; }
        else if (dt & 0x4000) { int n = get32(big + i); i += 4 + dsz * n; }
        int form = big[i]; i += 1;
        if (form == 1) i += 3 * dsz;
        else if (form == 2) { int n = get16(big + i); i += 2 + n * dsz; }
        if (prop == 0xD215 && val >= 0) return val;
        seen++;
    }
    return 0;
}

static int download_all(const char *dir) {
    int n = 0;
    for (;;) {
        int v = sfi();
        if (!(v & 0x8000)) break;
        uint32_t h = 0xFFFFC001;
        int dl = 0;
        uint8_t info[512];
        int rc = op(0x1008, &h, 1, NULL, 0, info, &dl);
        char name[128] = "obj.bin";
        if (rc == 0x2001 && dl >= 52) {
            int k = info[52];
            if (k > 0 && k < 60) {
                int o = 0;
                for (int j = 0; j < k; j++) { uint16_t c = get16(info + 53 + j * 2); if (c && c < 128) name[o++] = (char)c; }
                name[o] = 0;
            }
        }
        rc = op(0x1009, &h, 1, NULL, 0, big, &dl);
        if (rc == 0x2001 && dl > 0) {
            char path[512];
            snprintf(path, sizeof path, "%s/%s", dir, name);
            FILE *f = fopen(path, "wb");
            if (f) { fwrite(big, 1, dl, f); fclose(f); printf("saved %s %d\n", path, dl); }
            n++;
        }
        if (n > 20) break;
        usleep(400000);
    }
    return n;
}

static int find_cam(void) {
    for (int b = 1; b < 8; b++) {
        char dp[64];
        snprintf(dp, sizeof dp, "/dev/bus/usb/%03d", b);
        DIR *d = opendir(dp);
        if (!d) continue;
        struct dirent *e;
        while ((e = readdir(d))) {
            if (e->d_name[0] == '.') continue;
            char p[128];
            snprintf(p, sizeof p, "%s/%s", dp, e->d_name);
            int f = open(p, O_RDWR);
            if (f < 0) continue;
            uint8_t desc[18];
            int r = read(f, desc, 18);
            if (r == 18 && get16(desc + 8) == 0x054C) { closedir(d); return f; }
            close(f);
        }
        closedir(d);
    }
    return -1;
}

int main(int argc, char **argv) {
    int K = argc > 1 ? atoi(argv[1]) : 2;
    int step = argc > 2 ? atoi(argv[2]) : 5;
    const char *dir = argc > 3 ? argv[3] : "/data/local/tmp/shots";
    int af = argc > 4 ? atoi(argv[4]) : 0;
    mkdir(dir, 0777);
    fd = find_cam();
    if (fd < 0) { printf("no sony usb device\n"); return 1; }
    unsigned one = 1, zero = 0;
    ioctl(fd, IOCTL_DISCONNECT, &zero);
    printf("setconf %d claim %d\n", ioctl(fd, IOCTL_SETCONF, &one), ioctl(fd, IOCTL_CLAIM, &zero));
    unsigned e81 = 0x81, e02 = 0x02;
    ioctl(fd, IOCTL_CLEAR, &e81); ioctl(fd, IOCTL_CLEAR, &e02);
    ptp_reset();
    usleep(400000);
    uint8_t data[4096]; int dl;
    uint32_t p1 = 1;
    int rc = op(0x1002, &p1, 1, NULL, 0, data, &dl);
    printf("open 0x%04x\n", rc);
    if (rc != 0x2001 && rc != 0x201E) return 1;
    rc = op(0x1001, NULL, 0, NULL, 0, big, &dl);
    printf("devinfo 0x%04x\n", rc);
    uint32_t s1[3] = {1,0,0}, s2[3] = {2,0,0}, s3[3] = {3,0,0}, sv[3] = {0x12C,0,0};
    op(0x9201, s1, 3, NULL, 0, data, &dl);
    op(0x9201, s2, 3, NULL, 0, data, &dl);
    op(0x9202, sv, 3, NULL, 0, data, &dl);
    op(0x9201, s3, 3, NULL, 0, data, &dl);
    /* drain stale */
    int st = download_all(dir);
    if (st) printf("drained %d\n", st);
    uint8_t on[2] = {2,0}, off[2] = {1,0};
    uint32_t mf = 0xD2D2, s1c = 0xD2C1, s2c = 0xD2C2, nf = 0xD2D1;
    if (af) {
        op(0x9207, &mf, 1, off, 2, data, &dl); usleep(600000);
        op(0x9207, &s1c, 1, on, 2, data, &dl); usleep(1400000);
        op(0x9207, &s1c, 1, off, 2, data, &dl); usleep(500000);
        printf("AF locked\n");
    }
    rc = op(0x9207, &mf, 1, on, 2, data, &dl);
    printf("MF 0x%04x\n", rc);
    int pos = 0;
    /* shot at 0 */
    op(0x9207, &s2c, 1, on, 2, data, &dl); usleep(250000);
    op(0x9207, &s2c, 1, off, 2, data, &dl);
    for (int t = 0; t < 60; t++) { if (sfi() & 0x8000) break; usleep(1500000); }
    download_all(dir);
    printf("shot 0\n");
    for (int i = 0; i < K; i++) { int16_t s = -step; op(0x9207, &nf, 1, (uint8_t*)&s, 2, data, &dl); pos -= step; usleep(300000);
        op(0x9207, &s2c, 1, on, 2, data, &dl); usleep(250000); op(0x9207, &s2c, 1, off, 2, data, &dl);
        for (int t = 0; t < 60; t++) { if (sfi() & 0x8000) break; usleep(1500000); }
        download_all(dir); printf("shot %d\n", pos); }
    for (int i = 0; i < K; i++) { int16_t s = step; op(0x9207, &nf, 1, (uint8_t*)&s, 2, data, &dl); pos += step; usleep(300000); }
    for (int i = 0; i < K; i++) { int16_t s = step; op(0x9207, &nf, 1, (uint8_t*)&s, 2, data, &dl); pos += step; usleep(300000);
        op(0x9207, &s2c, 1, on, 2, data, &dl); usleep(250000); op(0x9207, &s2c, 1, off, 2, data, &dl);
        for (int t = 0; t < 60; t++) { if (sfi() & 0x8000) break; usleep(1500000); }
        download_all(dir); printf("shot %d\n", pos); }
    for (int i = 0; i < K; i++) { int16_t s = -step; op(0x9207, &nf, 1, (uint8_t*)&s, 2, data, &dl); pos -= step; usleep(300000); }
    op(0x9207, &mf, 1, off, 2, data, &dl);
    printf("back at %d, MF released, DONE\n", pos);
    close(fd);
    return 0;
}
