#include "capture_gate.h"
#define run_cases adapter_cases
#include "menu_cases.c"
#undef run_cases
static int ready,down,stuck,processing;
static int usable(void){return ready;}
static int hold(void){down=1;return 0;}
static int release(void){if(!stuck)down=0;return 0;}
static int released(void){return processing?CG_PROCESSING:!down;}
static const struct timed_ops ops={usable,hold,release,released};
#define CHECK(x) do{if(!(x))return __LINE__+30;}while(0)
int run_cases(void){
 int rc=adapter_cases();if(rc)return rc;
 static struct capture_gate g;
 unsigned times[]={45,60,90,120,180,240,300,600,87};
 ready=1;
 for(unsigned i=0;i<9;i++){
  uint32_t start=0xfffff000u,end=start+times[i]*1000u;
  CHECK(!cg_arm(&g,&ops,times[i])&&cg_begin(&g)==DN_BUSY);
  CHECK(!cg_press(&g,start)&&down);
  CHECK(!cg_poll(&g,end-1,0)&&down);
  CHECK(!cg_poll(&g,end,0)&&!down&&g.state==CG_IDLE);
 }
 CHECK(cg_arm(&g,0,60)==DN_NOBACKEND);
 CHECK(cg_arm(&g,&ops,601)==DN_RANGE);
 CHECK(!cg_arm(&g,&ops,60)&&!cg_press(&g,0));
 stuck=1;
 CHECK(cg_press(&g,10)==DN_BUSY&&cg_begin(&g)==DN_BUSY);
 stuck=0;
 CHECK(!cg_poll(&g,300,0)&&!down);
 /* release timeout: CG_RELEASING cannot wedge the shared gate / DOF forever */
 stuck=1;
 CHECK(!cg_arm(&g,&ops,60)&&!cg_press(&g,1000));
 CHECK(cg_poll(&g,61000,0)==DN_BUSY&&g.state==CG_RELEASING);
 CHECK(cg_poll(&g,61000u+CG_RELEASE_TIMEOUT_MS-1u,0)==DN_BUSY&&g.state==CG_RELEASING);
 CHECK(cg_poll(&g,61000u+CG_RELEASE_TIMEOUT_MS,0)==CG_ETIMEOUT&&g.state==CG_IDLE);
 down=0; stuck=0;
 processing=1;
 CHECK(!cg_arm(&g,&ops,5)&&!cg_press(&g,0xfffff000u));
 uint32_t rel=0xfffff000u+5000u;
 CHECK(cg_poll(&g,rel,0)==DN_BUSY);
 CHECK(cg_poll(&g,rel+4000u,0)==DN_BUSY&&cg_begin(&g)==DN_BUSY);
 CHECK(cg_arm(&g,&ops,10)==DN_BUSY&&g.state==CG_RELEASING);
 processing=0;
 CHECK(!cg_poll(&g,rel+5000u,0)&&g.state==CG_IDLE);
 processing=1;
 CHECK(!cg_arm(&g,&ops,600)&&!cg_press(&g,0));
 CHECK(cg_press(&g,2000)==DN_BUSY);
 CHECK(cg_poll(&g,6999,0)==DN_BUSY);
 CHECK(cg_poll(&g,7000,0)==CG_ETIMEOUT&&g.state==CG_IDLE);
 CHECK(!cg_arm(&g,&ops,5)&&!cg_press(&g,0));
 CHECK(cg_poll(&g,5000,0)==DN_BUSY);
 CHECK(cg_poll(&g,12999,0)==DN_BUSY);
 CHECK(cg_poll(&g,13000,0)==CG_ETIMEOUT&&g.state==CG_IDLE);
 processing=0;
 CHECK(!cg_arm(&g,&ops,60)&&!cg_press(&g,0));
 ready=0;
 CHECK(!cg_poll(&g,10,0)&&!down);
 ready=1;
 setup("DSC",1,2,DM_MODE_FIXED);
 CHECK(!cg_begin(&g)&&cg_pending(&g));
 CHECK(cg_arm(&g,&ops,45)==DN_BUSY);
 CHECK(cg_next(&g)==DN_BUSY&&cg_end(&g,0)==DN_BUSY);
 CHECK(!dof_menu_written(g.shot,1,"_DOF0001.ARW")&&cg_pending(&g));
 CHECK(!dof_menu_written(g.shot,1,"_DOF0001.JPG")&&!cg_pending(&g));
 CHECK(!cg_next(&g)&&cg_pending(&g));
 CHECK(!dof_menu_written(g.shot,1,"DOF0002.JPG")&&cg_pending(&g));
 CHECK(dof_menu_written(g.shot,1,"DOF0002.JPEG")==DN_DUP&&cg_pending(&g));
 CHECK(!dof_menu_written(g.shot,1,"DOF0002.ARW")&&!cg_pending(&g));
 CHECK(!cg_end(&g,0)&&st_eq(S.active,"DSC"));
 for(unsigned i=0;i<100;i++){
  CHECK(!cg_arm(&g,&ops,120)&&!cg_press(&g,0));
  CHECK(cg_begin(&g)==DN_BUSY);
  CHECK(!cg_poll(&g,120000,0)&&g.state==CG_IDLE&&!down);
  setup("DSC",1,1,DM_MODE_FIXED);
  CHECK(!cg_begin(&g)&&cg_pending(&g));
  CHECK(!dof_menu_written(g.shot,1,"DOF0001.ARW"));
  CHECK(!cg_end(&g,0)&&st_eq(S.active,"DSC"));
 }
 setup("DSC",1,2,DM_MODE_FIXED);
 CHECK(!cg_begin(&g));
 CHECK(!dof_menu_written(g.shot,1,"DOF0001.ARW"));
 CHECK(!cg_end(&g,1)&&st_eq(S.active,"DSC"));
 CHECK(cg_begin(&g)==DN_ELOCK);
 dof_menu_reset();
 CHECK(!cg_begin(&g)&&!cg_pending(&g)&&!cg_end(&g,0));
 return 0;
}

