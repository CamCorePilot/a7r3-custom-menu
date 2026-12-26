#ifndef A7_DOF_NAME_H
#define A7_DOF_NAME_H
#include <stdint.h>
/* Offline DOF prefix-window state machine (menu-ui). Pure logic: no libc, no
 * allocation, no I/O, no device access. Default OFF: nothing happens until an
 * explicit dn_enable(). The real camera backend is unverified (reports 01/02),
 * so every backend hook is optional and fails closed (DN_NOBACKEND); no real
 * read/write path is fabricated here and none is wired into product.c.
 *
 * Evidence basis (do not exceed):
 *  - TP0001661970: prefix is 3 chars, A-Z/0-9/_, first char not '_', applies
 *    to both card slots. "DOF" itself is valid (report 01 C12).
 *  - strings.txt: PREFIX(default=DSC)(length=3); FILE_NO_SERIES/FILE_NO_RESET;
 *    DCF command docs: dirNumber(100-999), fileNumber(0001-9999). Firmware
 *    CommonDcfMsv ctor sets m_maxRecFileNum=9999 and GetNextRecNum wraps
 *    fileNo>9999 to 1 while bumping the directory number. Digit width is
 *    unasserted (5-digit padded display); dn_name_ok() checks charset + range.
 *  - The machine never issues a number reset and never touches FILE_NO_*;
 *    serials continue (report 01 A4, unverified on device).
 *  - Numbered mode uses D01-D99 instead of DOF as the prefix;
 *    cycling the group never resets the serial (report 01 A6).
 *
 * Window closure follows report 02: open only by explicit enable (ds_request
 * point), closed by finish/cancel/recover (ds_finish convergence); there is no
 * persistent override, so ordinary shooting keeps the user prefix by default.
 * A write still in flight at close is recorded (DN_F_INFLIGHT); a late write
 * confirmation is accepted only against the exact pending serial (DN_F_LATE).
 *
 * Backend hooks return 0 on success, nonzero on failure. A NULL hook (or NULL
 * backend) means "unavailable" and fails closed; it never means success. */
/* Phases live in their own numeric space: DN_LOCKED used to share the value 9
 * with the error DN_RANGE, so a phase could be misread as an error code. */
#define DN_PHASE_BASE 0x100
enum {DN_OFF=DN_PHASE_BASE,DN_IDLE,DN_SAVED,DN_REQUESTED,DN_VERIFIED,DN_OPEN,DN_CLOSING,DN_RESTORED,DN_RECOVERED,DN_LOCKED};
enum {DN_OK=0,DN_BUSY,DN_STATE,DN_STALE,DN_BADPREFIX,DN_NOBACKEND,DN_VERIFY,DN_NAME,DN_DUP,DN_RANGE,DN_ELOCK,DN_INTERNAL,DN_FOREIGN};
enum {DN_F_INFLIGHT=1u,DN_F_LATE=2u,DN_F_RESERVED=4u,DN_F_NUMBERED=8u};
#define DN_PFX_LEN 3
#define DN_SERIAL_MAX 9999u
#define DN_GROUP_MAX 99u
#define DN_IMAGE_MAGIC 0x444F4631u
struct dn_backend {uint32_t abi,bytes;
 int(*read_prefix)(char*);int(*set_prefix)(const char*);int(*verify_prefix)(char*);};
struct dn_control {uint32_t txn,group,next_serial,pending,shots,error,flags,saved_ok,phase;
 char saved[DN_PFX_LEN+1];const struct dn_backend *be;};
struct dn_status {uint32_t phase,txn,group,next_serial,pending,shots,error,flags,saved_ok;char saved[DN_PFX_LEN+1];};
_Static_assert(sizeof(struct dn_status)==40,"dn status");
struct dn_image {uint32_t magic,crc,txn,group,next_serial,pending,shots,error,flags,saved_ok,phase;
 char saved[DN_PFX_LEN+1];uint32_t pad;};
/* Pure checks: 3 chars from the evidenced charset, first char not '_'; and a
 * camera-style name (3-char prefix + decimal serial, value 1..9999, width
 * unasserted, optional .ARW/.JPG/.JPEG suffix). */
int dn_prefix_ok(const char*);
int dn_name_ok(const char*,uint32_t*);
void dn_init(struct dn_control*,const struct dn_backend*);
/* enable = save the user prefix, reserve a group, then
 * request DOF or the numbered prefix D01..D99. start is the serial the next confirmed shot
 * will take (1..9999; continuation, never a reset). Fails closed on any
 * backend error: verify restoration before unlocking. */
int dn_enable_numbered(struct dn_control*,uint32_t,const char*,uint32_t);
int dn_enable(struct dn_control*,uint32_t txn,const char user[DN_PFX_LEN],uint32_t start);
/* First-shot preparation: prove the active prefix is DOF by readback before
 * any frame is admitted. dn_shoot only reserves the serial (pending); the
 * number is consumed only when dn_written confirms the actual file name. */
int dn_verify(struct dn_control*,uint32_t txn);
int dn_shoot(struct dn_control*,uint32_t txn,uint32_t*serial);
/* Actual naming confirmation / deferred write drain. Duplicate confirmation
 * of an already-committed shot is DN_DUP and never increments twice. */
int dn_written(struct dn_control*,uint32_t txn,const char*name);
/* Validate one file event against the shot in flight WITHOUT consuming it:
 * several files (RAW+JPEG, two card slots) belong to the same reserved serial.
 * A name that is not the expected prefix+serial closes and locks the window. */
int dn_check(struct dn_control*,uint32_t txn,const char*name);
/* A file event that belongs to nobody in this window (unknown capture, or a
 * frame taken while the window was open): fail closed and block new naming. */
int dn_foreign(struct dn_control*,uint32_t txn);
/* Someone changed the prefix while the window was open: keep that later
 * setting (never overwrite it), drop the window and report DN_FOREIGN. The
 * caller must prove which prefix is active before opening a new window. */
int dn_yield(struct dn_control*,uint32_t txn);
/* Explicitly abandon an unconfirmed reservation after the window already
 * failed closed and the saved prefix is proven active again; the next window
 * takes its serial from the source. Never call this to make a timeout look
 * like a confirmed write. */
int dn_drop_pending(struct dn_control*,uint32_t txn);
/* Sole convergence points (ds_finish semantics): restore the saved user
 * prefix and prove it by readback. Zero confirmed shots consume nothing. */
int dn_finish(struct dn_control*,uint32_t txn);
int dn_cancel(struct dn_control*,uint32_t txn);
/* Power-loss recovery: a reloaded active window is DN_RECOVERED (fail-closed,
 * no shooting); dn_restore_user proves the saved prefix is active again. */
int dn_restore_user(struct dn_control*,uint32_t txn);
/* Error lock release requires proof that the saved user prefix is active. */
int dn_recover(struct dn_control*,uint32_t txn);
void dn_report(const struct dn_control*,struct dn_status*);
void dn_save_image(const struct dn_control*,struct dn_image*);
int dn_load_image(struct dn_control*,const struct dn_image*);
#endif
