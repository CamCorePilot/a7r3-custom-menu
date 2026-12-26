#pragma once
#include "dof_menu.h"
/* One serialized UI owner. Time is monotonic milliseconds, modulo 2^32. */
enum {CG_IDLE,CG_DOF,CG_ARMED,CG_EXPOSING,CG_RELEASING};
#define CG_RELEASE_TIMEOUT_MS 3000u
#define CG_PROCESSING 2 /* released() reports post-capture work, not idle */
#define CG_ETIMEOUT 0x100
struct timed_ops {
 int (*bulb_ready)(void);
 int (*hold)(void);
 int (*release)(void);
 int (*released)(void);
};
struct capture_gate {
 unsigned state,named;
 uint32_t shot,started,duration,rel_started,rel_last_release;
 const struct timed_ops *ops;
};
int cg_begin(struct capture_gate*);
int cg_next(struct capture_gate*);
int cg_pending(struct capture_gate*);
int cg_end(struct capture_gate*,int);
int cg_arm(struct capture_gate*,const struct timed_ops*,unsigned);
int cg_press(struct capture_gate*,uint32_t);
int cg_poll(struct capture_gate*,uint32_t,int);
