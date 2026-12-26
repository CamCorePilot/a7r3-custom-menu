/* menu-bss-dump: READ-ONLY dump of the .bss of /usr/lib/CautionConfig.so inside the running im.elf.
 * That .bss holds the runtime-constructed CmnViewSettingNode objects (the stock menu tree, 15,647 x 40 bytes).
 * Safety: identity checks first (boot_id, im.elf and lib SHA-256, lib inode == mapped inode); /proc/PID/mem is opened O_RDONLY;
 * no ptrace, no target writes; output goes only to /tmp_bt (must be tmpfs, i.e. RAM) with O_EXCL; refuses if space is short.
 * usage: md PART     (PART = 0..2, each part is a third of the .bss)  -> /tmp_bt/b<PART>.bin and /tmp_bt/md.txt */
#define _GNU_SOURCE
#define _FILE_OFFSET_BITS 64
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <dirent.h>
#include <sys/stat.h>
#include <sys/types.h>
#include <sys/vfs.h>
#include "sha256_local.h"

#define LIBPATH "/usr/lib/CautionConfig.so"
#define LIBSHA "b20e2b195f1c71731c50b977e3f76b5dfeace3079f9f572c6fa6f0fcefe7d1fa"
#define LIBSIZE 10114464u
#define IMSHA "866729eb0bc1e6f5aba04d8bf8e45491985afe89a078ccb106a1ce2476865225"
#define BSS_VA 0x9ad010u
#define BSS_LEN 0xb2788u
#define NPARTS 3u
#define TMPFS_MAGIC 0x01021994

static FILE *rep;
static void say(const char *fmt, ...) __attribute__((format(printf, 1, 2)));
#include <stdarg.h>
static void say(const char *fmt, ...) { va_list a; va_start(a, fmt); vprintf(fmt, a); va_end(a); if (rep) { va_start(a, fmt); vfprintf(rep, fmt, a); va_end(a); } }

static unsigned hv(char c) { return c >= '0' && c <= '9' ? c - '0' : c >= 'a' && c <= 'f' ? c - 'a' + 10 : 99; }
static int hashfd(int f, const char *want, unsigned exact, unsigned limit) {
  struct stat a; if (fstat(f, &a) || !S_ISREG(a.st_mode) || a.st_size <= 0) return 0;
  if ((exact && (uint64_t)a.st_size != exact) || (uint64_t)a.st_size > limit) return 0;
  struct sha256 h; sha_init(&h); uint8_t buf[4096], sum[32]; uint64_t total = 0;
  for (;;) { ssize_t n = pread(f, buf, sizeof buf, total); if (n < 0) return 0; if (!n) break; total += (uint64_t)n; if (total > limit) return 0; sha_add(&h, buf, (unsigned)n); }
  sha_end(&h, sum); if (total != (uint64_t)a.st_size) return 0;
  for (unsigned i = 0; i < 32; i++) if (sum[i] != hv(want[i * 2]) * 16 + hv(want[i * 2 + 1])) return 0;
  return 1;
}
static int small(const char *p, char *b, unsigned n) { int f = open(p, O_RDONLY | O_CLOEXEC); if (f < 0) return -1; int z = (int)read(f, b, n); close(f); return z; }
static unsigned find_pid(void) {
  DIR *d = opendir("/proc"); if (!d) return 0; struct dirent *e; unsigned pid = 0, hits = 0;
  while ((e = readdir(d))) { char *end; unsigned long v = strtoul(e->d_name, &end, 10); if (*end || !v) continue;
    char p[64], l[128]; snprintf(p, sizeof p, "/proc/%lu/exe", v); ssize_t n = readlink(p, l, sizeof l - 1);
    if (n > 0) { l[n] = 0; if (!strcmp(l, "/usr/bin/im.elf")) { pid = (unsigned)v; hits++; } } }
  closedir(d); return hits == 1 ? pid : 0;
}
static int starttime(unsigned pid, uint64_t *out) {
  char p[64], b[2048]; snprintf(p, sizeof p, "/proc/%u/stat", pid); int n = small(p, b, sizeof b - 1); if (n <= 0) return 0; b[n] = 0;
  char *s = strrchr(b, ')'); if (!s || s[1] != ' ' || s[3] != ' ') return 0; s += 4; uint64_t v = 0;
  for (unsigned k = 4; k <= 22; k++) { char *e; v = strtoull(s, &e, 10); if (e == s) return 0; s = e + 1; } *out = v; return 1;
}

int main(int ac, char **av) {
  if (ac != 2 || av[1][0] < '0' || av[1][0] > '2' || av[1][1]) { fprintf(stderr, "usage: md PART(0..2)\n"); return 2; }
  unsigned part = (unsigned)(av[1][0] - '0');
  unsigned chunk = (BSS_LEN + NPARTS - 1) / NPARTS, off = part * chunk, len = off + chunk > BSS_LEN ? BSS_LEN - off : chunk;
  struct statfs fs; if (statfs("/tmp_bt", &fs) || (uint32_t)fs.f_type != TMPFS_MAGIC) { fprintf(stderr, "/tmp_bt is not tmpfs: refuse\n"); return 3; }
  if ((uint64_t)fs.f_bavail * (uint64_t)fs.f_bsize < (uint64_t)len + 65536u) { fprintf(stderr, "not enough free space in /tmp_bt\n"); return 3; }
  char rn[] = "/tmp_bt/md.txt"; int rf = open(rn, O_WRONLY | O_CREAT | O_TRUNC | O_CLOEXEC, 0600); rep = rf >= 0 ? fdopen(rf, "w") : NULL;
  unsigned pid = find_pid(); if (!pid) { say("FAIL: im.elf pid not unique\n"); return 4; }
  char boot[64]; if (small("/proc/sys/kernel/random/boot_id", boot, 40) != 37) { say("FAIL: boot_id\n"); return 4; } boot[36] = 0;
  uint64_t st0; if (!starttime(pid, &st0)) { say("FAIL: starttime\n"); return 4; }
  say("pid=%u start=%llu boot=%s part=%u va=%#x len=%u\n", pid, (unsigned long long)st0, boot, part, BSS_VA + off, len);
  char p[64]; snprintf(p, sizeof p, "/proc/%u/exe", pid); int ex = open(p, O_RDONLY | O_CLOEXEC);
  if (ex < 0 || !hashfd(ex, IMSHA, 0, 64u * 1024u * 1024u)) { say("FAIL: im.elf hash\n"); return 5; } close(ex);
  int lf = open(LIBPATH, O_RDONLY | O_NOFOLLOW | O_CLOEXEC); if (lf < 0 || !hashfd(lf, LIBSHA, LIBSIZE, LIBSIZE)) { say("FAIL: lib hash\n"); return 5; }
  struct stat ls; if (fstat(lf, &ls)) return 5;
  say("identity ok (im.elf + CautionConfig.so hashes match)\n");
  /* find the base of the lib mapping (offset 0, same inode) and verify the bss range is mapped readable */
  snprintf(p, sizeof p, "/proc/%u/maps", pid); FILE *mf = fopen(p, "r"); if (!mf) { say("FAIL: maps\n"); return 6; }
  char line[1024]; uint32_t base = 0; int found = 0;
  static struct { uint32_t lo, hi; int rd; } mp[4096]; unsigned mc = 0;
  while (fgets(line, sizeof line, mf) && mc < 4096) { unsigned long long lo, hi, o, ino; unsigned ma, mi; char perm[8];
    if (sscanf(line, "%llx-%llx %7s %llx %x:%x %llu", &lo, &hi, perm, &o, &ma, &mi, &ino) != 7) continue;
    if (hi > 0xffffffffull) continue; mp[mc].lo = (uint32_t)lo; mp[mc].hi = (uint32_t)hi; mp[mc].rd = perm[0] == 'r'; mc++;
    if (o == 0 && ino == (unsigned long long)ls.st_ino && strstr(line, "CautionConfig.so") && !found) { base = (uint32_t)lo; found = 1; } }
  fclose(mf);
  if (!found) { say("FAIL: CautionConfig.so is not mapped in im.elf (open the camera menu once, then retry)\n"); return 6; }
  uint32_t a0 = base + BSS_VA + off, a1 = a0 + len; unsigned ok = 0;
  for (unsigned i = 0; i < mc; i++) if (mp[i].rd && a0 >= mp[i].lo && a1 <= mp[i].hi) ok = 1;
  /* the range may span adjacent mappings: accept if every 4 KiB page is covered */
  if (!ok) { ok = 1; for (uint32_t a = a0 & ~4095u; a < a1; a += 4096) { int cov = 0; for (unsigned i = 0; i < mc; i++) if (mp[i].rd && a >= mp[i].lo && a < mp[i].hi) cov = 1; if (!cov) { ok = 0; break; } } }
  if (!ok) { say("FAIL: bss range not fully mapped/readable\n"); return 6; }
  say("lib base=%#x  read range=%#x..%#x\n", base, a0, a1);
  snprintf(p, sizeof p, "/proc/%u/mem", pid);
  int mf2 = open(p, O_RDONLY | O_CLOEXEC); if (mf2 < 0) { say("FAIL: open mem\n"); return 7; }
  char on[40]; snprintf(on, sizeof on, "/tmp_bt/b%u.bin", part);
  int of = open(on, O_WRONLY | O_CREAT | O_EXCL | O_CLOEXEC, 0600); if (of < 0) { say("FAIL: cannot create %s (exists?)\n", on); return 8; }
  uint8_t hdr[64]; memset(hdr, 0, sizeof hdr); memcpy(hdr, "A7DM", 4);
  uint32_t hv32[6] = {1, part, NPARTS, base, BSS_VA + off, len}; memcpy(hdr + 4, hv32, sizeof hv32); memcpy(hdr + 28, boot, 36);
  if (write(of, hdr, sizeof hdr) != (ssize_t)sizeof hdr) { say("FAIL: write hdr\n"); return 8; }
  static uint8_t buf[4096]; unsigned done = 0, bad = 0;
  while (done < len) { unsigned n = len - done > sizeof buf ? (unsigned)sizeof buf : len - done;
    ssize_t r = pread(mf2, buf, n, (off_t)(a0 + done)); if (r != (ssize_t)n) { memset(buf, 0, n); bad += n; }
    if (write(of, buf, n) != (ssize_t)n) { say("FAIL: write data\n"); return 8; } done += n; }
  close(of); close(mf2);
  uint64_t st1; if (!starttime(pid, &st1) || st1 != st0) { say("WARN: im.elf restarted during the dump; discard it\n"); return 9; }
  say("done part=%u bytes=%u unreadable=%u -> %s\n", part, len, bad, on);
  if (rep) fclose(rep);
  return bad ? 10 : 0;
}
