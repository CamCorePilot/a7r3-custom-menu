/* tests/menu_cases.c - end-to-end cases through the REAL menu adapter
 * (src/a7r3-native-ui/menu-ui/dof_menu.c) with a simulated source.
 *
 * Pure C, no libc, no system dependencies, no main(): the supervisor compiles
 * this together with dof_name.c and dof_menu.c and calls run_cases(); it
 * returns 0 when all cases pass, otherwise the failing case number (1-based).
 *
 * Everything here is a simulation. The real prefix interface, the next-serial
 * source, the write-event channel and the persistence are UNVERIFIED (reports
 * 01/02) and stay unavailable in the product build: product.c installs no
 * source, so every entry point there still fails closed. No device, card, USB
 * or I/O is touched and nothing is deployed.
 */
#include "dof_menu.h"

#ifndef NULL
#define NULL ((void*)0)
#endif

static int st_eq(const char *a, const char *b) {
    while (*a && *a == *b) { a++; b++; }
    return *a == *b;
}

/* ---- simulated source: prefix state, next serial, files per frame, image ---- */
struct msrc {
    char active[DN_PFX_LEN + 1];
    char override[DN_PFX_LEN + 1];
    uint32_t serial, files;
    int read_fail, set_fail, verify_fail, serial_fail, files_fail, save_fail, load_fail;
    int have_image;
    struct dn_image img;
};
static struct msrc S;

static void cp3(char *d, const char *s) { d[0] = s[0]; d[1] = s[1]; d[2] = s[2]; d[3] = '\0'; }
static int m_read(char *o) { if (S.read_fail) return 1; cp3(o, S.active); return 0; }
static int m_set(const char *p) { if (S.set_fail) return 1; cp3(S.active, p); return 0; }
static int m_verify(char *o) {
    if (S.verify_fail) return 1;
    cp3(o, S.override[0] ? S.override : S.active);
    return 0;
}
static int m_serial(uint32_t *v) { if (S.serial_fail) return 1; *v = S.serial; return 0; }
static int m_files(uint32_t *v) { if (S.files_fail) return 1; *v = S.files; return 0; }
static int m_save(const struct dn_image *i) { if (S.save_fail) return 1; S.img = *i; S.have_image = 1; return 0; }
static int m_load(struct dn_image *i) { if (S.load_fail || !S.have_image) return 1; *i = S.img; return 0; }
static const struct dm_source SRC = {DM_SRC_ABI, sizeof(struct dm_source),
                                    m_read, m_set, m_verify, m_serial, m_files, m_save, m_load};

/* reset the adapter and the simulated source, then install the source */
static void setup(const char *user, uint32_t serial, uint32_t files, unsigned mode) {
    dof_menu_reset();
    cp3(S.active, user);
    S.override[0] = '\0';
    S.serial = serial; S.files = files;
    S.read_fail = S.set_fail = S.verify_fail = 0;
    S.serial_fail = S.files_fail = S.save_fail = S.load_fail = 0;
    S.have_image = 0;
    dof_menu_install(&SRC);
    dof_menu_set_mode(mode);
}

/* ---- case 1: no source installed -> every entry point fails closed ---- */
static int m01(void) {
    struct dn_status s; uint32_t n;
    dof_menu_reset();
    if (dof_menu_flow_start(1) != DN_NOBACKEND) return 1;
    if (dof_menu_flow_stop(1) != DN_STATE) return 1;
    if (dof_menu_flow_abort(1) != DN_STATE) return 1;
    if (dof_menu_shot(1, &n) != DN_NOBACKEND) return 1;
    if (dof_menu_written(1, 1, "DOF0001.ARW") != DN_NOBACKEND) return 1;
    dof_menu_status(&s);
    return !(s.phase == DN_OFF && !s.pending && !s.shots && !s.saved_ok);
}

/* ---- case 2: source installed but mode OFF -> window never opens ---- */
static int m02(void) {
    struct dn_status s;
    setup("DSC", 1, 1, DM_MODE_OFF);
    if (dof_menu_flow_start(1) != DN_STATE) return 1;
    if (dof_menu_txn()) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_OFF) return 1;
    return !st_eq(S.active, "DSC");
}

/* ---- case 3: fixed DOF happy path, one file per frame ---- */
static int m03(void) {
    struct dn_status s; uint32_t n = 0, t1;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) != DN_OK) return 1;
    t1 = dof_menu_txn();
    if (!t1 || !st_eq(S.active, "DOF")) return 1;
    if (dof_menu_shot(10, &n) != DN_OK || n != 1u) return 1;
    if (!dn_name_ok("_D031234.JPG",&n) || n!=1234 || dn_prefix_ok("_DOF") ||
        dn_name_ok("__DOF0001.ARW",0) || dn_name_ok("_DOF.ARW",0)) return 1;
    if (dof_menu_written(10, 1, "_DOF0001.ARW") != DN_OK) return 1;
    dof_menu_status(&s);
    if (s.shots != 1 || s.pending || s.next_serial != 2) return 1;
    if (dof_menu_flow_stop(1) != DN_OK) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_RESTORED || s.shots != 1) return 1;
    return !st_eq(S.active, "DSC") || dof_menu_txn();
}

/* ---- case 4: unique txn per bracket; a stale frame from the previous
 *      bracket landing in the next window fails closed ---- */
static int m04(void) {
    uint32_t n, t1, t2;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) != DN_OK) return 1;
    t1 = dof_menu_txn();
    if (dof_menu_shot(10, &n) || dof_menu_written(10, 1, "DOF0001.ARW")) return 1;
    if (dof_menu_flow_stop(1)) return 1;
    S.serial = 2;                                  /* the source reports the real next serial */
    if (dof_menu_flow_start(1) != DN_OK) return 1;
    t2 = dof_menu_txn();
    if (t1 == t2 || !t2) return 1;
    if (dof_menu_shot(20, &n) != DN_OK) return 1;
    if (dof_menu_written(10, 1, "DOF0001.JPG") != DN_FOREIGN) return 1;   /* previous bracket */
    if (!st_eq(S.active, "DSC")) return 1;
    return dof_menu_flow_start(1) != DN_ELOCK;
}

/* ---- case 5: the switch is proven by readback before the first frame ---- */
static int m05(void) {
    uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    cp3(S.override, "XYZ");               /* readback disagrees with the request */
    if (dof_menu_flow_start(1) != DN_VERIFY) return 1;
    if (dof_menu_txn()) return 1;
    if (!st_eq(S.active, "DSC")) return 1;        /* restore attempted and proven */
    if (dof_menu_flow_start(1) != DN_ELOCK) return 1;
    return dof_menu_shot(1, &n) != DN_STATE;
}

/* ---- case 6: numbered mode; a zero-frame window keeps the group, a confirmed
 *      frame consumes it ---- */
static int m06(void) {
    struct dn_status s; uint32_t n;
    setup("XYZ", 40, 1, DM_MODE_NUMBERED);
    if (dof_menu_flow_start(1) != DN_OK || !st_eq(S.active, "D01")) return 1;
    if (dof_menu_flow_stop(1) != DN_OK) return 1;
    dof_menu_status(&s);
    if (s.group != 1 || s.shots) return 1;
    if (dof_menu_flow_start(1) != DN_OK || !st_eq(S.active, "D01")) return 1;   /* reused */
    if (dof_menu_shot(1, &n) != DN_OK || n != 40u) return 1;
    if (dof_menu_written(1, 1, "D010040.ARW") != DN_OK) return 1;
    if (dof_menu_flow_stop(1) != DN_OK || !st_eq(S.active, "XYZ")) return 1;
    S.serial = 41;                                 /* the source reports the real next serial */
    if (dof_menu_flow_start(1) != DN_OK || !st_eq(S.active, "D02")) return 1;
    if (dof_menu_shot(2, &n) != DN_OK || n != 41u) return 1;
    if (dof_menu_written(2, 1, "D020041.ARW") != DN_OK) return 1;
    return dof_menu_flow_stop(1) != DN_OK || !st_eq(S.active, "XYZ");
}

/* ---- case 7: RAW+JPEG - two files confirm ONE frame; a third file for that
 *      frame is not ours ---- */
static int m07(void) {
    struct dn_status s; uint32_t n, e, sn, cap;
    setup("DSC", 7, 2, DM_MODE_FIXED);
    if (dof_menu_flow_start(1)) return 1;
    if (dof_menu_shot(10, &n) != DN_OK || n != 7u) return 1;
    if (dof_menu_written(10, 1, "DOF0007.ARW") != DN_OK) return 1;
    dof_menu_progress(&e, &sn, &cap);
    if (e != 2 || sn != 1 || cap != 10) return 1;
    dof_menu_status(&s);
    if (s.shots || s.pending != 7u) return 1;        /* nothing consumed yet */
    if (dof_menu_written(10, 1, "DOF0007.JPG") != DN_OK) return 1;
    dof_menu_status(&s);
    if (s.shots != 1 || s.pending || s.next_serial != 8) return 1;
    if (dof_menu_written(10, 1, "DOF0007.JPEG") != DN_FOREIGN) return 1;   /* third file */
    return !st_eq(S.active, "DSC");
}

/* ---- case 8: two card slots - same name on both media; a repeat of an
 *      already counted file never counts twice ---- */
static int m08(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 3, 2, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(10, 1, "DOF0003.ARW") != DN_OK) return 1;
    if (dof_menu_written(10, 1, "DOF0003.ARW") != DN_DUP) return 1;   /* same medium+kind */
    if (dof_menu_written(10, 2, "DOF0003.ARW") != DN_OK) return 1;   /* second slot */
    dof_menu_status(&s);
    if (s.shots != 1 || s.next_serial != 4) return 1;
    return dof_menu_flow_stop(1) != DN_OK || !st_eq(S.active, "DSC");
}

/* ---- case 9: no convergence while a file of the last frame is outstanding ---- */
static int m09(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 5, 2, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(10, 1, "DOF0005.ARW") != DN_OK) return 1;
    if (dof_menu_flow_stop(1) != DN_BUSY) return 1;      /* still open */
    dof_menu_status(&s);
    if (s.phase != DN_OPEN || !st_eq(S.active, "DOF")) return 1;
    if (dof_menu_written(10, 1, "DOF0005.JPG") != DN_OK) return 1;
    if (dof_menu_flow_stop(1) != DN_OK) return 1;
    return !st_eq(S.active, "DSC");
}

/* ---- case 10: an ordinary frame taken while the window is open is not ours:
 *      fail closed, restore, block new naming until proof ---- */
static int m10(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(99, 1, "DOF0002.ARW") != DN_FOREIGN) return 1;   /* unknown capture */
    dof_menu_status(&s);
    if (s.phase != DN_LOCKED || !st_eq(S.active, "DSC")) return 1;
    if (dof_menu_flow_start(1) != DN_ELOCK) return 1;
    if (dof_menu_clear() != DN_OK) return 1;            /* proof: saved prefix active */
    dof_menu_status(&s);
    if (s.phase != DN_IDLE) return 1;
    S.serial = 3;                                  /* the foreign frame consumed 2 */
    if (dof_menu_flow_start(1) != DN_OK) return 1;
    if (dof_menu_shot(11, &n) != DN_OK || n != 3u) return 1;
    if (dof_menu_written(11, 1, "DOF0003.ARW") != DN_OK) return 1;
    return dof_menu_flow_stop(1) != DN_OK;
}

/* ---- case 11: an ordinary frame right after a closed bracket changes nothing ---- */
static int m11(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(10, 1, "DOF0001.ARW") || dof_menu_flow_stop(1)) return 1;
    if (dof_menu_written(11, 1, "DSC0002.ARW") != DN_STALE) return 1;   /* ordinary frame */
    dof_menu_status(&s);
    if (s.phase != DN_RESTORED || s.shots != 1) return 1;
    return !st_eq(S.active, "DSC");
}

/* ---- case 12: early stop with a frame in flight - abort restores, blocks new
 *      naming, and the late file is still accounted for ---- */
static int m12(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_flow_stop(1) != DN_BUSY) return 1;
    if (dof_menu_flow_abort(1) != DN_OK) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_RESTORED || !(s.flags & DN_F_INFLIGHT)) return 1;
    if (!st_eq(S.active, "DSC")) return 1;
    if (dof_menu_flow_start(1) != DN_ELOCK) return 1;    /* blocked until reconciled */
    if (dof_menu_clear() != DN_BUSY) return 1;           /* file still outstanding */
    if (dof_menu_written(10, 1, "DOF0001.ARW") != DN_OK) return 1;   /* late but exact */
    dof_menu_status(&s);
    if (s.shots != 1 || !(s.flags & DN_F_LATE)) return 1;
    if (dof_menu_clear() != DN_OK) return 1;
    S.serial = 2;
    if (dof_menu_flow_start(1) != DN_OK) return 1;
    if (dof_menu_shot(11, &n) != DN_OK || n != 2u) return 1;
    if (dof_menu_written(11, 1, "DOF0002.ARW") != DN_OK) return 1;
    return dof_menu_flow_stop(1) != DN_OK;
}

/* ---- case 13: slow card - the next frame is refused until the previous
 *      frame's files are confirmed (one pending frame at a time) ---- */
static int m13(void) {
    uint32_t n, n2 = 0;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_shot(11, &n2) != DN_BUSY) return 1;
    if (n2) return 1;
    if (dof_menu_written(10, 1, "DOF0001.ARW") != DN_OK) return 1;
    if (dof_menu_shot(11, &n2) != DN_OK || n2 != 2u) return 1;
    return dof_menu_flow_stop(1) != DN_BUSY;             /* frame 11 still in flight */
}

/* ---- case 14: a file carrying the user prefix is not the window's file ---- */
static int m14(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(10, 1, "DSC0001.ARW") != DN_NAME) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_LOCKED || s.error != DN_NAME) return 1;
    return !st_eq(S.active, "DSC") || dof_menu_flow_start(1) != DN_ELOCK;
}

/* ---- case 15: a file with the wrong serial is not the reserved frame ---- */
static int m15(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(10, 1, "DOF0002.ARW") != DN_NAME) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_LOCKED || s.shots) return 1;
    return !st_eq(S.active, "DSC");
}

/* ---- case 16: serial ceiling 9999 - the frame is confirmed, then the window
 *      locks and new naming is blocked ---- */
static int m16(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 9999, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n) || n != 9999u) return 1;
    if (dof_menu_written(10, 1, "DOF9999.ARW") != DN_RANGE) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_LOCKED || s.error != DN_RANGE || s.shots != 1) return 1;
    if (!st_eq(S.active, "DSC")) return 1;
    return dof_menu_flow_start(1) != DN_ELOCK;
}

/* ---- case 17: the restore write is rejected - an attempted restore is not a
 *      success; the block is only released when the saved prefix is proven ---- */
static int m17(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(10, 1, "DOF0001.ARW")) return 1;
    S.set_fail = 1;
    if (dof_menu_flow_stop(1) != DN_VERIFY) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_LOCKED || !st_eq(S.active, "DOF")) return 1;
    if (dof_menu_clear() != DN_VERIFY) return 1;        /* still DOF: no proof */
    S.set_fail = 0;
    cp3(S.active, "DSC");                              /* prefix restored out of band */
    if (dof_menu_clear() != DN_OK) return 1;
    return dof_menu_flow_start(1) != DN_OK;
}

/* ---- case 18: readback disagrees at close - lock, and the block survives
 *      until a readback proves the saved prefix ---- */
static int m18(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(10, 1, "DOF0001.ARW")) return 1;
    S.verify_fail = 1;
    if (dof_menu_flow_stop(1) != DN_VERIFY) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_LOCKED || !st_eq(S.active, "DSC")) return 1;
    if (dof_menu_clear() != DN_VERIFY) return 1;
    S.verify_fail = 0;
    if (dof_menu_clear() != DN_OK) return 1;
    return dof_menu_flow_start(1) != DN_OK;
}

/* ---- case 19: power loss mid-window - the reloaded window never shoots and
 *      only re-arms after the saved prefix is proven active again ---- */
static int m19(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_persist_save() != DN_OK) return 1;
    dof_menu_reset();                                  /* power loss */
    dof_menu_install(&SRC);
    dof_menu_set_mode(DM_MODE_FIXED);
    if (dof_menu_persist_load() != DN_OK) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_RECOVERED) return 1;
    if (dof_menu_shot(11, &n) != DN_STATE) return 1;    /* no frame before proof */
    if (dof_menu_flow_start(1) != DN_BUSY) return 1;
    if (dof_menu_restore_user() != DN_OK) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_IDLE || !st_eq(S.active, "DSC")) return 1;
    if (dof_menu_flow_start(1) != DN_ELOCK) return 1;    /* unconfirmed frame at power loss */
    if (dof_menu_clear() != DN_OK) return 1;             /* explicit acknowledgment */
    S.serial = 2;                                  /* the in-flight frame took 1 */
    if (dof_menu_flow_start(1) != DN_OK) return 1;
    if (dof_menu_shot(11, &n) != DN_OK || n != 2u) return 1;
    if (dof_menu_written(11, 1, "DOF0002.ARW") != DN_OK) return 1;
    return dof_menu_flow_stop(1) != DN_OK;
}

/* ---- case 20: a damaged persisted image is refused, nothing is loaded ---- */
static int m20(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_persist_save() != DN_OK) return 1;
    S.img.crc ^= 1u;
    dof_menu_reset();
    dof_menu_install(&SRC);
    if (dof_menu_persist_load() != DN_INTERNAL) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_OFF || s.saved_ok) return 1;
    S.img.crc ^= 1u;
    return dof_menu_persist_load() != DN_OK;
}

/* ---- case 21: the user changes the prefix while the window is open - the
 *      later setting is kept, never overwritten, and new naming is blocked ---- */
static int m21(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(10, 1, "DOF0001.ARW")) return 1;
    cp3(S.active, "XYZ");                              /* user setting, out of band */
    if (dof_menu_flow_stop(1) != DN_FOREIGN) return 1;
    if (!st_eq(S.active, "XYZ")) return 1;             /* not overwritten */
    if (dof_menu_flow_start(1) != DN_ELOCK) return 1;
    if (dof_menu_clear() != DN_VERIFY) return 1;        /* saved prefix is not active */
    cp3(S.active, "DSC");
    if (dof_menu_clear() != DN_OK) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_IDLE) return 1;
    return dof_menu_flow_start(1) != DN_OK;
}

/* ---- case 22: repeats and late events never count twice ---- */
static int m22(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    if (dof_menu_flow_start(1) || dof_menu_shot(10, &n)) return 1;
    if (dof_menu_written(10, 1, "DOF0001.ARW") != DN_OK) return 1;
    if (dof_menu_written(10, 1, "DOF0001.ARW") != DN_DUP) return 1;   /* repeat */
    dof_menu_status(&s);
    if (s.shots != 1 || s.next_serial != 2) return 1;
    if (dof_menu_flow_stop(1) != DN_OK) return 1;
    if (dof_menu_written(10, 1, "DOF0001.ARW") != DN_STALE) return 1;  /* after close */
    dof_menu_status(&s);
    return !(s.phase == DN_RESTORED && s.shots == 1);
}

/* ---- case 23: install guards ---- */
static int m23(void) {
    struct dm_source bad = SRC;
    uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    bad.abi = 0;
    if (dof_menu_install(&bad) != DN_INTERNAL) return 1;
    bad = SRC;
    bad.next_serial = 0;
    if (dof_menu_install(&bad) != DN_NOBACKEND) return 1;
    if (dof_menu_flow_start(1) != DN_OK) return 1;
    if (dof_menu_install(&SRC) != DN_BUSY) return 1;    /* no swap under an open window */
    if (dof_menu_install(0) != DN_BUSY) return 1;
    if (dof_menu_shot(10, &n) != DN_OK) return 1;
    return dof_menu_flow_stop(1) != DN_BUSY;
}

/* ---- case 24: source failures and capture-id rules fail closed ---- */
static int m24(void) {
    struct dn_status s; uint32_t n;
    setup("DSC", 1, 1, DM_MODE_FIXED);
    S.serial_fail = 1;
    if (dof_menu_flow_start(1) != DN_NOBACKEND) return 1;
    dof_menu_status(&s);
    if (s.phase != DN_OFF || dof_menu_txn()) return 1;
    S.serial_fail = 0;
    S.read_fail = 1;
    if (dof_menu_flow_start(1) != DN_NOBACKEND) return 1;
    S.read_fail = 0;
    cp3(S.active, "_AB");                              /* not an evidenced prefix */
    if (dof_menu_flow_start(1) != DN_BADPREFIX) return 1;
    cp3(S.active, "DSC");
    S.files_fail = 1;
    if (dof_menu_flow_start(1) != DN_OK) return 1;
    if (dof_menu_shot(10, &n) != DN_NOBACKEND) return 1;   /* no frame admitted */
    S.files_fail = 0;
    if (dof_menu_shot(0, &n) != DN_STALE) return 1;
    if (dof_menu_shot(10, &n) != DN_OK) return 1;
    if (dof_menu_written(10, 1, "DOF0001.ARW") != DN_OK) return 1;
    if (dof_menu_shot(10, &n) != DN_STALE) return 1;        /* ids must increase */
    return dof_menu_flow_stop(1) != DN_OK;
}

int run_cases(void) {
    int (*const fns[])(void) = {
        m01, m02, m03, m04, m05, m06, m07, m08, m09, m10, m11, m12,
        m13, m14, m15, m16, m17, m18, m19, m20, m21, m22, m23, m24,
    };
    unsigned i;
    for (i = 0; i < sizeof(fns) / sizeof(fns[0]); i++) {
        int r = fns[i]();
        if (r) return (int)(i + 1);
    }
    return 0;
}
