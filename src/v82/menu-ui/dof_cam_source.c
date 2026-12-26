#include "dof_cam_source.h"
#include "dof_name.h"

extern void *dlsym(void *, const char *);
extern void *dlopen(const char *, int);
extern void mp_trace_f(const char *, uint32_t, uint32_t, uint32_t);

#define LIBOBJ_INIT_OFF 0x87bf1au
#define OBJ_ISSUE_SYNC_OFF 0x85ba38u
#define OBJ_PFX_READ_OFF 0x85b904u
#define OBJ_PFX_HOLDER_OFF 0x57f0u

typedef int (*fn_get_inst)(const char *, int, void **);
typedef int (*fn_issue_sync)(void *, void *, void *);
typedef void (*fn_msg_c2)(void *, unsigned, unsigned);
typedef void (*fn_msg_c0)(void *);
typedef void (*fn_msg_d)(void *);
typedef void (*fn_add_param)(void *, unsigned, const void *);
typedef void *(*fn_get_param)(const void *, unsigned, unsigned);
typedef void (*fn_pa_c3)(void *, const char *, int);
typedef void (*fn_pa_d)(void *);
typedef int (*fn_std_get)(const void *);
typedef void (*fn_pfx_read)(void *, char *, unsigned);

typedef int (*fn_fs_first)(const char *, unsigned, unsigned char *);
typedef int (*fn_fs_next)(unsigned char *);
typedef unsigned (*fn_fs_mounts)(void);

static struct {
 uint32_t ready;
 void *obj;
 uintptr_t lo_bias;
 fn_get_inst gi;
 fn_issue_sync sync;
 fn_msg_c2 mc2;
 fn_msg_c0 mc0;
 fn_msg_d md;
 fn_add_param ap;
 fn_get_param gp;
 fn_pa_c3 pa_c3;
 fn_pa_d pa_d;
 fn_std_get std_get;
 fn_pfx_read pfx_read;
 fn_fs_first fs_first;
 fn_fs_next fs_next;
 fn_fs_mounts fs_mounts;
} c;

static int str_eq3(const char *a, const char *b) {
 return a[0] == b[0] && a[1] == b[1] && a[2] == b[2];
}
static int name_is(const char *n, const char *lit) {
 while (*lit && *n && *n == *lit) { n++; lit++; }
 return *n == 0 && *lit == 0;
}
static unsigned name_len(const char *s) {
 unsigned n = 0;
 while (s[n]) n++;
 return n;
}

static int resolve_obj(void) {
 if (c.obj) return 0;
 if (!c.gi) c.gi = (fn_get_inst)(uintptr_t)dlsym(0, "_ZN3MWF5ObjIf11GetInstanceEPKciPPv");
 if (!c.sync) c.sync = (fn_issue_sync)(uintptr_t)dlsym(0, "_ZN3MWF5ObjIf16IssueCommandSyncEPvPNS_6ObjMsgES3_");
 if (!c.mc2) c.mc2 = (fn_msg_c2)(uintptr_t)dlsym(0, "_ZN3MWF6ObjMsgC1Ejj");
 if (!c.mc0) c.mc0 = (fn_msg_c0)(uintptr_t)dlsym(0, "_ZN3MWF6ObjMsgC1Ev");
 if (!c.md) c.md = (fn_msg_d)(uintptr_t)dlsym(0, "_ZN3MWF6ObjMsgD1Ev");
 if (!c.ap) c.ap = (fn_add_param)(uintptr_t)dlsym(0, "_ZN3MWF6ObjMsg8AddParamEjRKNS_5ParamE");
 if (!c.gp) c.gp = (fn_get_param)(uintptr_t)dlsym(0, "_ZNK3MWF6ObjMsg8GetParamEjNS_5Param4TypeE");
 if (!c.pa_c3) c.pa_c3 = (fn_pa_c3)(uintptr_t)dlsym(0, "_ZN3MWF19ParamArray_TemplateIcLNS_5Param4TypeE35EEC1EPKci");
 if (!c.pa_d) c.pa_d = (fn_pa_d)(uintptr_t)dlsym(0, "_ZN3MWF19ParamArray_TemplateIcLNS_5Param4TypeE35EED1Ev");
 if (!c.std_get) c.std_get = (fn_std_get)(uintptr_t)dlsym(0, "_ZNK3MWF17ParamStd_TemplateIiLNS_5Param4TypeE7EE8GetValueEv");
 if (!c.pfx_read) {
  void *ini = dlsym(0, "ObjCntMgr_Init");
  if (ini) {
   c.lo_bias = ((uintptr_t)ini & ~1u) - LIBOBJ_INIT_OFF;
   c.pfx_read = (fn_pfx_read)(uintptr_t)(c.lo_bias + OBJ_PFX_READ_OFF | 1u);
  }
 }
 if (!c.gi || !c.sync || !c.mc2 || !c.mc0 || !c.md || !c.ap || !c.gp || !c.pa_c3 || !c.pa_d || !c.std_get || !c.pfx_read || !c.lo_bias)
  return -1;
 void *obj = 0;
 int rc = c.gi("ObjCntMgr", 0, &obj);
 if (rc != 0 || !obj) {
  mp_trace_f("dnerr", 1u, (uint32_t)rc, 0);
  return -2;
 }
 uint32_t *vt = *(uint32_t **)obj;
 if (!vt || ((vt[5] ^ (uint32_t)(c.lo_bias + OBJ_ISSUE_SYNC_OFF)) & ~1u) != 0) {
  mp_trace_f("dnerr", 2u, (uint32_t)(uintptr_t)vt, vt ? vt[5] : 0);
  return -3;
 }
 c.obj = obj;
 return 0;
}

static void *pfx_holder(void) {
 if (!c.obj) return 0;
 void *h = *(void **)((char *)c.obj + OBJ_PFX_HOLDER_OFF);
 if (!h) return 0;
 unsigned char *buf = *(unsigned char **)((char *)h + 0x1c);
 uint32_t sz = *(volatile uint32_t *)((char *)h + 0x20);
 if (!buf || sz < 3u || sz > 64u) return 0;
 return h;
}

static int cam_read_prefix(char *out) {
 if (!out) return -1;
 if (resolve_obj()) return -2;
 void *h = pfx_holder();
 if (!h) return -3;
 char buf[8];
 for (unsigned i = 0; i < 8; i++) buf[i] = 0;
 c.pfx_read(h, buf, 4);
 out[0] = buf[0]; out[1] = buf[1]; out[2] = buf[2]; out[3] = 0;
 return 0;
}

static int cam_set_prefix(const char *p) {
 if (!p || !dn_prefix_ok(p)) return -1;
 if (resolve_obj()) return -2;
 uint64_t pa[8], msg[16], res[16];
 for (unsigned i = 0; i < 8; i++) pa[i] = 0;
 for (unsigned i = 0; i < 16; i++) { msg[i] = 0; res[i] = 0; }
 c.pa_c3(pa, p, 3);
 c.mc2(msg, 0x3700u, 0x1040u);
 c.mc0(res);
 c.ap(msg, 0x1083u, pa);
 void *chk = c.gp(msg, 0x1083u, 0x23u);
 int rc = chk ? c.sync(c.obj, msg, res) : -1;
 int pval = 0;
 if (rc == 0) {
  void *rp = c.gp(res, 0x1001u, 7u);
  if (rp) pval = c.std_get(rp);
 }
 c.pa_d(pa);
 c.md(msg);
 c.md(res);
 if (rc != 0 || pval != 0) {
  mp_trace_f("dnerr", 3u, (uint32_t)rc, (uint32_t)pval);
  return -3;
 }
 char back[4] = {0, 0, 0, 0};
 if (cam_read_prefix(back) || !str_eq3(back, p)) {
  mp_trace_f("dnerr", 4u, (uint8_t)back[0] | ((uint8_t)back[1] << 8) | ((uint8_t)back[2] << 16), (uint8_t)p[0] | ((uint8_t)p[1] << 8) | ((uint8_t)p[2] << 16));
  return -4;
 }
 return 0;
}

static int cam_verify_prefix(char *out) { return cam_read_prefix(out); }

static int resolve_fs(void) {
 if (c.fs_first && c.fs_next && c.fs_mounts) return 0;
 void *h = 0;
 if (!c.fs_first) c.fs_first = (fn_fs_first)(uintptr_t)dlsym(0, "Fsys_FindFirst");
 if (!c.fs_next) c.fs_next = (fn_fs_next)(uintptr_t)dlsym(0, "Fsys_FindNext");
 if (!c.fs_mounts) c.fs_mounts = (fn_fs_mounts)(uintptr_t)dlsym(0, "Fsys_GetMountDrives");
 if (!c.fs_first || !c.fs_next || !c.fs_mounts) {
  h = dlopen("libInfraFsys.so", 2);
  if (!h) return -1;
  if (!c.fs_first) c.fs_first = (fn_fs_first)(uintptr_t)dlsym(h, "Fsys_FindFirst");
  if (!c.fs_next) c.fs_next = (fn_fs_next)(uintptr_t)dlsym(h, "Fsys_FindNext");
  if (!c.fs_mounts) c.fs_mounts = (fn_fs_mounts)(uintptr_t)dlsym(h, "Fsys_GetMountDrives");
 }
 return (c.fs_first && c.fs_next && c.fs_mounts) ? 0 : -2;
}

static void make_root_path(char *dst, char letter) {
 dst[0] = letter; dst[1] = ':'; dst[2] = '\\'; dst[3] = '*'; dst[4] = 0;
}

static void make_path(char *dst, unsigned dstsz, char letter, const char *sub, const char *pat) {
 unsigned i = 0;
 dst[i++] = letter; dst[i++] = ':'; dst[i++] = '\\';
 const char *dcim = "DCIM";
 while (*dcim && i + 1u < dstsz) dst[i++] = *dcim++;
 if (sub && *sub) {
  if (i + 1u < dstsz) dst[i++] = '\\';
  while (*sub && i + 1u < dstsz) dst[i++] = *sub++;
 }
 if (pat) {
  if (i + 1u < dstsz) dst[i++] = '\\';
  while (*pat && i + 1u < dstsz) dst[i++] = *pat++;
 }
 dst[i] = 0;
}

/* Copies safe filename out of Fsys find result before any next() call. */
static int fb_name(const unsigned char *fb, char *dst, unsigned cap) {
 const char *p = *(const char *const *)fb;
 unsigned char attr = fb[0x26];
 if (!p || (attr & 0x08u)) return -1;
 unsigned i = 0;
 for (; i + 1u < cap && p[i]; i++) {
  unsigned char ch = (unsigned char)p[i];
  if (ch < 0x20u || ch > 0x7eu) return -2;
  dst[i] = p[i];
 }
 dst[i] = 0;
 if (!i || name_is(dst, ".") || name_is(dst, "..")) return -3;
 return attr & 0x10u ? 1 : 0; /* 1 dir, 0 file */
}

static char card_roots[8];
static unsigned card_nroots, card_root_age;

static void refresh_roots(void) {
 card_nroots = 0;
 card_root_age = 30u;
 int fsrc = resolve_fs();
 unsigned m = fsrc ? 0u : c.fs_mounts();
 if (!fsrc) {
  uint64_t fbb[0x828 / 8u + 2u];
  unsigned char *fb = (unsigned char *)fbb;
  for (unsigned b = 0; b < 25u && card_nroots < 8u; b++) {
   if (!(m & (1u << b))) continue;
   char p[32];
   make_root_path(p, (char)('A' + b));
   int rc = c.fs_first(p, 0x80u, fb);
   int has_dcim = 0;
   for (unsigned k = 0; rc == 0 && k < 256u; k++) {
    char nm[48];
    int t = fb_name(fb, nm, sizeof nm);
    if (t == 1 && name_is(nm, "DCIM")) { has_dcim = 1; break; }
    rc = c.fs_next(fb);
   }
   if (has_dcim) card_roots[card_nroots++] = (char)('A' + b);
  }
 }
 static uint32_t last_sig;
 uint32_t sig = (m ^ (card_nroots << 24) ^ ((unsigned)(fsrc & 0xff) << 16)) + 1u;
 if (sig != last_sig) {
  last_sig = sig;
  mp_trace_f("fsm", m, (uint32_t)fsrc, card_nroots);
 }
}

static void sort_subnames_desc(char (*subs)[24], unsigned n) {
 for (unsigned i = 1; i < n; i++) {
  char key[24];
  for (unsigned q = 0; q < 24u; q++) key[q] = subs[i][q];
  unsigned j = i;
  while (j > 0) {
   unsigned k = 0;
   while (k < 24u && key[k] && key[k] == subs[j - 1u][k]) k++;
   if (k == 24u || (unsigned char)key[k] >= (unsigned char)subs[j - 1u][k]) break;
   for (unsigned q = 0; q < 24u; q++) subs[j][q] = subs[j - 1u][q];
   j--;
  }
  for (unsigned q = 0; q < 24u; q++) subs[j][q] = key[q];
 }
}

static unsigned folder_idx3(const char *nm) {
 unsigned v = 0;
 for (int i = 0; i < 3; i++) {
  if (nm[i] < '0' || nm[i] > '9') return 0;
  v = v * 10u + (unsigned)(nm[i] - '0');
 }
 return v;
}

static void scan_folder_max(char letter, const char *sub, uint32_t *maxv) {
 char path[96];
 make_path(path, sizeof path, letter, sub, "*");
 uint64_t obuf[0x828 / 8u + 2u];
 unsigned char *ofb = (unsigned char *)obuf;
 int frc = c.fs_first(path, 0x80u, ofb);
 for (unsigned k = 0; frc == 0 && k < 20000u; k++) {
  char nm[48];
  int t = fb_name(ofb, nm, sizeof nm);
  if (t == 0) {
   uint32_t ser = 0;
   if (dn_name_ok(nm, &ser) && ser > *maxv) *maxv = ser;
  }
  frc = c.fs_next(ofb);
 }
}

static int cam_next_serial(uint32_t *out) {
 if (!out) return -1;
 if (resolve_fs()) return -1;
 refresh_roots();
 uint32_t maxv = 0;
 for (unsigned r = 0; r < card_nroots; r++) {
  char subnames[64][24];
  unsigned nsub = 0;
  char path[96];
  uint64_t dbuf[0x828 / 8u + 2u];
  unsigned char *fb = (unsigned char *)dbuf;
  make_path(path, sizeof path, card_roots[r], 0, "*");
  int rc = c.fs_first(path, 0x80u, fb);
  for (unsigned k = 0; rc == 0 && k < 512u && nsub < 64u; k++) {
   char nm[48];
   int t = fb_name(fb, nm, sizeof nm);
   if (t == 1) {
    unsigned ln = name_len(nm);
    if (ln && ln < 24u && folder_idx3(nm) > 0u) {
     for (unsigned q = 0; q <= ln; q++) subnames[nsub][q] = nm[q];
     nsub++;
    }
   }
   rc = c.fs_next(fb);
  }
  unsigned maxidx = 0;
  for (unsigned s = 0; s < nsub; s++) {
   unsigned ix = folder_idx3(subnames[s]);
   if (ix > maxidx) maxidx = ix;
  }
  if (maxidx > 0u) {
   /* Only the newest folder generation matters (100xxxxx -> 101xxxxx ...):
    * after a rollover new files restart at 00001 while old folders keep large
    * serials, so a global max across folders would pin the stale high number. */
   for (unsigned s = 0; s < nsub; s++) {
    if (folder_idx3(subnames[s]) != maxidx) continue;
    scan_folder_max(card_roots[r], subnames[s], &maxv);
   }
  } else {
   /* No numbered subfolders: fall back to DCIM root files + any subfolder. */
   for (unsigned s = 0; s <= nsub; s++) {
    const char *sub = s == nsub ? 0 : subnames[s];
    if (s < nsub && (subnames[s][0] == 'S' && subnames[s][1] == 'y')) continue;
    scan_folder_max(card_roots[r], sub, &maxv);
   }
  }
 }
 /* Firmware CommonDcfMsv: m_maxRecFileNum=9999; GetNextRecNum wraps >9999 to 1
  * and bumps dirMakeFlg so the next shot opens the next numbered folder
  * (maxDirNo+1, i.e. 10x -> 10x+1). Predict that first new serial here. */
 if (maxv == DN_SERIAL_MAX) {
  *out = 1u;
  mp_trace_f("dnroll", maxv, *out, card_nroots);
  return 0;
 }
 if (maxv > DN_SERIAL_MAX) {
  mp_trace_f("dnerr", 5u, maxv, card_nroots);
  return -2;
 }
 *out = maxv + 1u;
 mp_trace_f("dnmax", maxv, *out, card_nroots);
 return 0;
}

static void target_prefix(const struct dn_status *st, char tp[4]) {
 tp[0] = 'D'; tp[1] = 'O'; tp[2] = 'F'; tp[3] = 0;
 if (st->flags & DN_F_NUMBERED) {
  unsigned g = st->group;
  tp[1] = (char)('0' + (g / 10u) % 10u);
  tp[2] = (char)('0' + g % 10u);
 }
}

static void cam_poll_files(void) {
 if (!dof_menu_txn()) return;
 uint32_t cap = 0;
 dof_menu_progress(0, 0, &cap);
 if (!cap) {
  struct dn_status st;
  dof_menu_status(&st);
  if (st.pending == 0u && st.phase == (uint32_t)DN_RESTORED) {
   int crc = dof_menu_clear();
   mp_trace_f("dnclr", (uint32_t)crc, st.phase, 0);
  }
  return;
 }
 if (!card_nroots || !card_root_age) refresh_roots();
 else card_root_age--;

 struct dn_status st;
 dof_menu_status(&st);
 if (!st.pending) return;
 char tp[4];
 target_prefix(&st, tp);

 unsigned budget = 15000u;
 static unsigned dnsee_cool;
 for (unsigned r = 0; r < card_nroots && cap; r++) {
  char subnames[64][24];
  unsigned nsub = 0;
  char path[96];
  uint64_t dbuf[0x828 / 8u + 2u];
  unsigned char *fb = (unsigned char *)dbuf;
  make_path(path, sizeof path, card_roots[r], 0, "*");
  int rc = c.fs_first(path, 0x80u, fb);
  for (unsigned k = 0; rc == 0 && k < 512u && nsub < 64u; k++) {
   char nm[48];
   int t = fb_name(fb, nm, sizeof nm);
   if (t == 1) {
    unsigned ln = name_len(nm);
    if (ln && ln < 24u) {
     for (unsigned q = 0; q <= ln; q++) subnames[nsub][q] = nm[q];
     nsub++;
    }
   }
   rc = c.fs_next(fb);
  }
  sort_subnames_desc(subnames, nsub);
  for (unsigned s = 0; s <= nsub && cap; s++) {
   const char *sub = s == nsub ? 0 : subnames[s];
   make_path(path, sizeof path, card_roots[r], sub, "*");
   uint64_t obuf[0x828 / 8u + 2u];
   unsigned char *ofb = (unsigned char *)obuf;
   int frc = c.fs_first(path, 0x80u, ofb);
   for (unsigned k = 0; frc == 0 && k < 20000u && budget; k++, budget--) {
    char nm[48];
    int t = fb_name(ofb, nm, sizeof nm);
    if (t == 0) {
     uint32_t ser = 0;
     const char *fp = nm[0] == '_' ? nm + 1 : nm;
     if (dn_name_ok(nm, &ser) && str_eq3(fp, tp)) {
      if (ser == st.pending) {
       int wrc = dof_menu_written(cap, r + 1u, nm);
       mp_trace_f("dnhit", ser, (uint32_t)wrc, r + 1u);
       dof_menu_progress(0, 0, &cap);
       if (!cap) return;
      } else if (++dnsee_cool >= 500u) {
       dnsee_cool = 0u;
       mp_trace_f("dnsee", ser, st.pending, cap);
      }
     }
    }
    frc = c.fs_next(ofb);
   }
   if (!budget) break;
  }
  if (!budget) break;
 }
}

static struct dm_source cam_src;

const struct dm_source *dof_cam_source(void) { return &cam_src; }

int dof_cam_ready(void) {
 if (c.ready) return 1;
 if (!cam_src.abi) {
  cam_src.abi = DM_SRC_ABI;
  cam_src.bytes = (uint32_t)sizeof cam_src;
  cam_src.read_prefix = cam_read_prefix;
  cam_src.set_prefix = cam_set_prefix;
  cam_src.verify_prefix = cam_verify_prefix;
  cam_src.next_serial = cam_next_serial;
  cam_src.files_per_shot = 0;
  cam_src.save_image = 0;
  cam_src.load_image = 0;
  int irc = dof_menu_install(&cam_src);
  mp_trace_f("dninit", (uint32_t)irc, (uint32_t)sizeof cam_src, 0);
  if (irc) return 0;
 }
 if (resolve_obj()) return 0;
 char p[4] = {0, 0, 0, 0};
 if (cam_read_prefix(p) || !dn_prefix_ok(p)) {
  mp_trace_f("dnerr", 6u, (uint8_t)p[0] | ((uint8_t)p[1] << 8) | ((uint8_t)p[2] << 16), 0);
  return 0;
 }
 c.ready = 1u;
 refresh_roots();
 return 1;
}

void dof_cam_tick(void) {
 static unsigned retry_cnt;
 if (!c.ready) {
  if (++retry_cnt < 50u) return;
  retry_cnt = 0u;
  if (!dof_cam_ready()) return;
  mp_trace_f("dninit", 1u, (uint32_t)(uintptr_t)c.obj, (uint32_t)c.lo_bias);
 }
 cam_poll_files();
}
