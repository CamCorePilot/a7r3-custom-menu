/* ILCE-7RM3 3.10 only. No arguments, only stdout, no target code execution.
 * Process discovery and SHA helpers adapted from menu-bss-dump.c. */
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
#include <sys/sysmacros.h>
#include "sha256_local.h"

#define IM_HASH "866729eb0bc1e6f5aba04d8bf8e45491985afe89a078ccb106a1ce2476865225"
#define MWF_HASH "95624bfda7ea333ba36495ec214a167646e50f64db32567332f84d06dcb5567b"
#define SYS_HASH "37c6edcab7f40872c0d358051c624481e47f5af85f0bd19bb3d456a8a5461b15"
#define MWF "/usr/lib/libMWF.so"
#define SYS "/usr/lib/libSysDef.so"
#define WORDS 192
#define TABLE_SLOT 0x41cc0u
#define MASK_OFFSET (0x164fc + 0x346 * WORDS * 4)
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

static int fail(const char *stage) {
    printf("{\"ok\":false,\"stage\":\"%s\"}\n", stage);
    return 1;
}

static int verified(const char *path, const char *digest, struct stat *st) {
    int fd = open(path, O_RDONLY | O_CLOEXEC);
    if (fd < 0) return -1;
    if (!hashfd(fd, digest, 0, 64u*1024*1024) || fstat(fd, st)) {
        close(fd);
        return -1;
    }
    return fd;
}

static int matches(const struct stat *s, unsigned ma, unsigned mi, unsigned long long ino) {
    return ino == s->st_ino && ma == major(s->st_dev) && mi == minor(s->st_dev);
}

/* Require the exact library mapping and a normal writable data region.
 * Never follow a pointer to a device mapping or accept a user-supplied address. */
static uint32_t check_maps(FILE *fp, const struct stat *mwf, const struct stat *sys,
                           uint32_t table) {
    char line[1024], perms[8], name[512];
    unsigned lo, hi, off, ma, mi, base=0, data=0;
    unsigned long long ino;
    int sys_found=0, valid_table=0;
    while (fgets(line, sizeof line, fp)) {
        name[0]=0;
        if (sscanf(line,"%x-%x %7s %x %x:%x %llu %511s",
                   &lo,&hi,perms,&off,&ma,&mi,&ino,name)<7 || hi<=lo) continue;
        if (!strcmp(name,MWF) && matches(mwf,ma,mi,ino)) {
            if (!off && !strcmp(perms,"r-xp")) {
                if (base || lo>UINT32_MAX-TABLE_SLOT) return 0;
                base=lo;
            }
            if (base && !strcmp(perms,"rw-p") && lo<=base+TABLE_SLOT &&
                base+TABLE_SLOT<=hi-4) data=1;
        }
        if (!strcmp(name,SYS) && !off && matches(sys,ma,mi,ino) &&
            !strcmp(perms,"r-xp")) sys_found=1;
        if (table && table>=lo && table<hi && hi-table>=WORDS*4 &&
            !strncmp(perms,"rw",2) && (!name[0] || name[0]=='[' ||
            !strcmp(name,MWF) || !strncmp(name,"/dev/shm/",9)))
            valid_table=1;
    }
    return !ferror(fp) && data && sys_found && (!table || valid_table) ? base : 0;
}

static uint32_t mapping(unsigned pid, struct stat *mwf, struct stat *sys, uint32_t table) {
    char path[64];
    snprintf(path,sizeof path,"/proc/%u/maps",pid);
    FILE *fp=fopen(path,"r");
    if (!fp) return 0;
    uint32_t base=check_maps(fp,mwf,sys,table);
    fclose(fp);
    return base;
}

static int report(const uint32_t *a,const uint32_t *mask,unsigned pid,uint64_t start) {
    unsigned group=(a[81]>>29)&7, hits=0, active=0;
    const char *inferred=group==1?"\"0x2285\"":group==2?"\"0x2286\"":
                         group==4?"\"0x2287\"":"null";
    for (unsigned i=0;i<WORDS;i++) active+=__builtin_popcount(a[i]);
    if (!active || active==WORDS*32) return fail("invalid_table");
    printf("{\"ok\":true,\"pid\":%u,\"start_ticks\":%llu,\"active_bits\":%u,"
           "\"factor_2621\":%u,\"factor_2622\":%u,\"factor_2623\":%u,"
           "\"c06a_inferred\":%s,\"blocking_factors_0x346\":[",
           pid,(unsigned long long)start,active,group&1,(group>>1)&1,group>>2,inferred);
    for (unsigned i=0;i<WORDS;i++) {
        uint32_t bits=a[i]&mask[i];
        for (unsigned j=0;j<32;j++) if (bits&(1u<<j)) {
            printf("%s%u",hits?",":"",32*i+j);
            hits++;
        }
    }
    printf("],\"inhibited_0x346\":%s}\n",hits?"true":"false");
    return 0;
}

static int stable(int fd,uint32_t slot,uint32_t table,uint32_t *a) {
    uint32_t b[WORDS], ptr;
    for (int i=0;i<3;i++) {
        if (pread(fd,a,sizeof b,table)!=sizeof b ||
            pread(fd,b,sizeof b,table)!=sizeof b ||
            pread(fd,&ptr,4,slot)!=4 || ptr!=table) return 0;
        if (!memcmp(a,b,sizeof b)) return 1;
    }
    return 0;
}

int main(int argc,char **argv) {
    (void)argv;
    if (argc!=1) return fail("no_arguments_allowed");
    unsigned pid=find_pid();
    uint64_t start,end;
    char path[64],boot[40],again[40];
    if (!pid || !starttime(pid,&start) ||
        small("/proc/sys/kernel/random/boot_id",boot,sizeof boot)!=37)
        return fail("identity");
    struct stat ex,mwf,sys;
    snprintf(path,sizeof path,"/proc/%u/exe",pid);
    int image=verified(path,IM_HASH,&ex);
    if (image<0) return fail("im_hash");
    int lib=verified(MWF,MWF_HASH,&mwf);
    if (lib<0) return fail("mwf_hash");
    int defs=verified(SYS,SYS_HASH,&sys);
    if (defs<0) return fail("sysdef_hash");
    uint32_t mask[WORDS],a[WORDS],table;
    if (pread(defs,mask,sizeof mask,MASK_OFFSET)!=sizeof mask ||
        mask[81]!=0xa0000000u) return fail("mask");
    uint32_t base=mapping(pid,&mwf,&sys,0);
    if (!base) return fail("library_maps");
    snprintf(path,sizeof path,"/proc/%u/mem",pid);
    int fd=open(path,O_RDONLY|O_CLOEXEC);
    if (fd<0) return fail("mem_open");
    uint32_t slot=base+TABLE_SLOT;
    if (pread(fd,&table,4,slot)!=4 || !table || table%4 ||
        mapping(pid,&mwf,&sys,table)!=base) return fail("table_mapping");
    if (!stable(fd,slot,table,a)) return fail("unstable_or_short_read");
    if (!starttime(pid,&end) || end!=start ||
        small("/proc/sys/kernel/random/boot_id",again,sizeof again)!=37 ||
        memcmp(boot,again,37) || mapping(pid,&mwf,&sys,table)!=base)
        return fail("identity_changed");
#ifdef FOCUS_TABLE_EXPORT
    printf("{\"ok\":true,\"pid\":%u,\"start_ticks\":%llu,\"words\":[",pid,(unsigned long long)start);
    for (unsigned j=0;j<WORDS;j++) printf("%s%u",j?",":"",a[j]);
    puts("]}");
    return 0;
#else
    return report(a,mask,pid,start);
#endif
}

