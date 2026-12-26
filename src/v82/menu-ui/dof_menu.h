#ifndef A7_DOF_MENU_H
#define A7_DOF_MENU_H
#include <stdint.h>
#include "dof_name.h"
/* Menu / DOF-flow glue for the DOF prefix window. Default OFF and fail-closed:
 * without an installed source every entry point returns DN_NOBACKEND / DN_STATE
 * and nothing on the camera changes. The real prefix read/write interface, the
 * next-serial source and the write-event channel are UNVERIFIED (reports
 * 01/02), so product.c installs nothing and only calls dof_menu_flow_start /
 * dof_menu_flow_stop. The simulated source exists only in tests
 * (tests/menu_cases.c), never in this module's product build.
 *
 * One window at a time. Each bracket gets its own transaction number, the
 * switch is proven by readback before the first frame, every file event is
 * matched to the frame's capture id and medium, and the window only converges
 * (restore of the user prefix) once every expected file of the last frame has
 * been confirmed. Anything else fails closed and blocks new naming. */
#define DM_MAX_FILES 4u
#define DM_SRC_ABI 0x444D5331u
enum {DM_MODE_OFF=0,DM_MODE_FIXED=1,DM_MODE_NUMBERED=2};
/* Hooks return 0 on success, nonzero on failure. read_prefix / set_prefix /
 * verify_prefix / next_serial are mandatory: a source without them is refused.
 * files_per_shot defaults to 1 when absent; save_image / load_image are the
 * optional power-loss persistence. */
struct dm_source {
 uint32_t abi,bytes;
 int(*read_prefix)(char*);        /* current user prefix, DN_PFX_LEN chars */
 int(*set_prefix)(const char*);
 int(*verify_prefix)(char*);      /* readback of the active prefix */
 int(*next_serial)(uint32_t*);    /* serial the next still will take */
 int(*files_per_shot)(uint32_t*); /* media x kinds expected per frame */
 int(*save_image)(const struct dn_image*);
 int(*load_image)(struct dn_image*);
};
void dof_menu_init(void);
/* Full adapter reset (test / recovery seam; product.c never calls it). */
void dof_menu_reset(void);
/* Install a source; NULL uninstalls and returns to the fail-closed default. */
int dof_menu_install(const struct dm_source*);
void dof_menu_set_mode(unsigned mode);
unsigned dof_menu_mode(void);
uint32_t dof_menu_txn(void);
/* ds_request start point: opens the window only with an installed source and a
 * mode other than DM_MODE_OFF; proves the switch before any frame. */
int dof_menu_flow_start(uint32_t txn);
/* ds_finish convergence point: restores the saved user prefix, but only when
 * no file of the frame in flight is still outstanding (else DN_BUSY). */
int dof_menu_flow_stop(uint32_t txn);
/* Forced convergence while files are outstanding: restores and then blocks new
 * naming until the outstanding writes are confirmed and dof_menu_clear(). */
int dof_menu_flow_abort(uint32_t txn);
/* Release a frame reservation that was never physically shot (abort while
 * waiting for the operator's shutter trigger, before any trigger press).
 * Clears pending/capture only; a real in-flight write must use flow_abort. */
int dof_menu_drop_unshot(uint32_t txn);
/* A frame is admitted only when the previous frame's files are all confirmed. */
int dof_menu_shot(uint32_t capture_id,uint32_t*serial);
/* One file event: capture id, medium (card slot) and the actual file name. */
int dof_menu_written(uint32_t capture_id,uint32_t medium,const char*name);
int dof_menu_persist_save(void);
int dof_menu_persist_load(void);
int dof_menu_restore_user(void);
/* Release the "new naming blocked" state: needs every outstanding write
 * confirmed and a readback proving the saved user prefix is active again. */
int dof_menu_clear(void);
void dof_menu_progress(uint32_t*expect,uint32_t*seen,uint32_t*capture);
const char *dof_menu_reason(void);
void dof_menu_status(struct dn_status*);
#endif
