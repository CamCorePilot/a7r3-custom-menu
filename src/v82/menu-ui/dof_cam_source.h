#ifndef A7_DOF_CAM_SOURCE_H
#define A7_DOF_CAM_SOURCE_H
#include <stdint.h>
#include "dof_menu.h"

/* Real-camera dm_source for DOF naming (A7R III v3.10). No simulated fallback:
 * prefix set/readback goes through the official ObjMsg 0x3700/0x1040 command on
 * ObjCntMgr plus the same internal prefix buffer the stock handler reads back;
 * serial source and write observation use libInfraFsys (PrFILE) drive letters. */
const struct dm_source *dof_cam_source(void);
/* Resolve + install once, then verify ObjCntMgr instance and a prefix read. */
int dof_cam_ready(void);
/* Called on the 100 ms resident tick: installs once and polls card files while
 * a naming transaction is open. */
void dof_cam_tick(void);

#endif
