#include "dof_menu.h"
/* Adapter between the menu / bracket flow and the naming state machine.
 * No libc, no I/O, no device access. Nothing is installed in the product
 * build, so every entry point fails closed and the stock shooting path,
 * driver timing and return-to-center are untouched. */
static struct dn_backend dm_be;
static struct {
 struct dn_control ctl;
 const struct dm_source *src;
 unsigned mode,done;
 uint32_t seq,txn,capture,last_capture,expect,seen;
 uint32_t key[DM_MAX_FILES];
 uint32_t last_key[DM_MAX_FILES],last_n;
 char win[DN_PFX_LEN+1];
 int blocked,recovered;
} dm;
static const char dm_reason[]="前缀读写与流水号来源未经验证，分组禁用";

static int dm_set(const char*p){
 if(!dm.src||!dm.src->set_prefix)return 1;
 return dm.src->set_prefix(p);
}
static int dm_verify(char*out){
 if(!dm.src||!dm.src->verify_prefix)return 1;
 int rc=dm.src->verify_prefix(out);
 /* Capture the SAME readback that dn_verify compares, never adopt a
    second, potentially foreign prefix between verification and use. */
 if(!rc && dm.ctl.phase==DN_REQUESTED){
  for(unsigned i=0;i<DN_PFX_LEN;i++)dm.win[i]=out[i];
  dm.win[DN_PFX_LEN]=0;
 }
 return rc;
}
static void dm_clear_shot(void){dm.capture=0;dm.expect=0;dm.seen=0;}
void dof_menu_init(void){
 if(dm.done)return;
 dn_init(&dm.ctl,0);
 dm.done=1;
}
void dof_menu_reset(void){
 dm.src=0;dm.mode=DM_MODE_OFF;dm.txn=0;dm.last_capture=0;dm.last_n=0;dm.blocked=0;dm.recovered=0;
 dm_clear_shot();
 dn_init(&dm.ctl,0);
 dm.done=1;
}
int dof_menu_install(const struct dm_source*s){
 if(!dm.done)dof_menu_init();
 if(dm.txn)return DN_BUSY;                       /* never swap under an open window */
 if(!s){dm.src=0;dm.ctl.be=0;return DN_OK;}
 if(s->abi!=DM_SRC_ABI||s->bytes!=sizeof *s)return DN_INTERNAL;
 if(!s->read_prefix||!s->set_prefix||!s->verify_prefix||!s->next_serial)return DN_NOBACKEND;
 dm.src=s;
 dm_be.abi=0x444F4600u;dm_be.bytes=sizeof dm_be;dm_be.read_prefix=0;
 dm_be.set_prefix=dm_set;dm_be.verify_prefix=dm_verify;
 dm.ctl.be=&dm_be;
 return DN_OK;
}
void dof_menu_set_mode(unsigned m){dm.mode=m>DM_MODE_NUMBERED?DM_MODE_OFF:m;}
unsigned dof_menu_mode(void){return dm.mode;}
uint32_t dof_menu_txn(void){return dm.txn;}

int dof_menu_flow_start(uint32_t txn){
 (void)txn;   /* product.c passes a constant; uniqueness comes from dm.seq */
 if(!dm.done)dof_menu_init();
 if(!dm.src)return DN_NOBACKEND;
 if(dm.mode==DM_MODE_OFF)return DN_STATE;
 if(dm.blocked)return DN_ELOCK;
 if(dm.ctl.phase==DN_LOCKED)return DN_ELOCK;     /* error lock: proof required first */
 if(dm.txn)return DN_BUSY;
 char user[DN_PFX_LEN+1];uint32_t start=0;
 user[0]=user[1]=user[2]=user[3]='\0';
 if(dm.src->read_prefix(user))return DN_NOBACKEND;
 user[DN_PFX_LEN]='\0';
 if(!dn_prefix_ok(user))return DN_BADPREFIX;
 if(dm.src->next_serial(&start))return DN_NOBACKEND;
 uint32_t n=++dm.seq;
 if(!n)n=++dm.seq;                               /* txn 0 is never valid */
 int rc=dm.mode==DM_MODE_NUMBERED?dn_enable_numbered(&dm.ctl,n,user,start)
                                 :dn_enable(&dm.ctl,n,user,start);
 if(rc)return rc;
 rc=dn_verify(&dm.ctl,n);                        /* prove the switch before the first frame */
 if(rc)return rc;

 dm.win[DN_PFX_LEN]='\0';
 dm.txn=n;dm.last_n=0;dm.recovered=0;dm_clear_shot();
 return DN_OK;
}
static int dm_prefix_ours(void){   /* 1 = ours, 0 = someone else changed it, -1 = cannot read back */
 char buf[DN_PFX_LEN+1];
 if(dm.src->verify_prefix(buf))return -1;
 return (buf[0]==dm.win[0]&&buf[1]==dm.win[1]&&buf[2]==dm.win[2])?1:0;
}
int dof_menu_flow_stop(uint32_t txn){
 (void)txn;
 if(!dm.done)dof_menu_init();
 if(!dm.src||!dm.txn)return DN_STATE;
 if(dm.ctl.phase==DN_LOCKED)return DN_ELOCK;     /* already failed closed */
 if(dm.capture||dm.ctl.pending)return DN_BUSY;   /* outstanding files: never converge */
 if(dm_prefix_ours()==0){                        /* a later user setting: keep it */
  int rc=dn_yield(&dm.ctl,dm.txn);
  dm.txn=0;dm_clear_shot();dm.blocked=1;
  return rc;
 }
 int rc=dn_finish(&dm.ctl,dm.txn);
 dm.txn=0;
 if(rc)dm.blocked=1;                             /* restore not proven: block new naming */
 return rc;
}
int dof_menu_flow_abort(uint32_t txn){
 (void)txn;
 if(!dm.done)dof_menu_init();
 if(!dm.src||!dm.txn)return DN_STATE;
 if(dm.ctl.phase==DN_LOCKED)return DN_ELOCK;
 if(dm_prefix_ours()==0){                        /* a later user setting: keep it */
  int y=dn_yield(&dm.ctl,dm.txn);
  dm.txn=0;dm_clear_shot();dm.blocked=1;
  return y;
 }
 int rc=dn_cancel(&dm.ctl,dm.txn);
 if(rc){dm.txn=0;dm.blocked=1;return rc;}
 if(dm.capture||dm.ctl.pending)dm.blocked=1;     /* late files may still land */
 else dm.txn=0;
 return rc;
}
int dof_menu_drop_unshot(uint32_t txn){
 if(!dm.done)dof_menu_init();
 if(!dm.src||!dm.txn)return DN_STATE;
 if(txn!=dm.txn)return DN_STALE;
 if(dm.ctl.phase==DN_LOCKED)return DN_ELOCK;
 if(!dm.capture||!dm.ctl.pending)return DN_STATE;
 if(dm.ctl.txn!=dm.txn)return DN_STALE;
 int rc=dn_drop_pending(&dm.ctl,dm.txn);
 if(rc)return rc;
 dm_clear_shot();
 return DN_OK;
}
int dof_menu_shot(uint32_t capture_id,uint32_t*serial){
 if(!dm.done)dof_menu_init();
 if(!dm.src)return DN_NOBACKEND;
 if(!serial||!capture_id)return DN_STALE;
 if(!dm.txn)return DN_STATE;
 if(capture_id<=dm.last_capture)return DN_STALE; /* capture ids must increase */
 if(dm.capture)return DN_BUSY;                   /* previous frame not fully confirmed */
 uint32_t files=1;
 if(dm.src->files_per_shot&&dm.src->files_per_shot(&files))return DN_NOBACKEND;
 if(!files||files>DM_MAX_FILES)return DN_INTERNAL;
 int rc=dn_shoot(&dm.ctl,dm.txn,serial);
 if(rc)return rc;
 dm.capture=capture_id;dm.last_capture=capture_id;dm.expect=files;dm.seen=0;
 return DN_OK;
}
static int dm_ext(const char*n){
 const char*e=0;uint32_t i;
 for(i=0;n[i];i++)if(n[i]=='.'){e=n+i+1;break;}
 if(!e)return 0;
 static const char*const names[3]={"ARW","JPG","JPEG"};
 for(i=0;i<3;i++){
  const char*a=e;const char*b=names[i];int ok=1;
  while(*b){char v=*a++;if(v>='a'&&v<='z')v-=32;if(v!=*b++){ok=0;break;}}
  if(ok&&!*a)return (int)i+1;
 }
 return 4;
}
int dof_menu_written(uint32_t capture_id,uint32_t medium,const char*name){
 if(!dm.done)dof_menu_init();
 if(!dm.src)return DN_NOBACKEND;
 if(!name)return DN_STALE;
 if(!dm.txn)return DN_STALE;                     /* window closed: never attributed */
 uint32_t k=((medium&0xFFFFu)<<8)|(uint32_t)dm_ext(name);
 uint32_t i;
 if(!dm.capture||capture_id!=dm.capture){
  if(!dm.capture&&capture_id==dm.last_capture){  /* frame already committed */
   for(i=0;i<dm.last_n;i++)if(dm.last_key[i]==k)return DN_DUP;
  }
  return dn_foreign(&dm.ctl,dm.txn);              /* a file that is not ours */
 }
 int rc=dn_check(&dm.ctl,dm.txn,name);
 if(rc)return rc;
 for(i=0;i<dm.seen;i++)if(dm.key[i]==k)return DN_DUP;
 /* JPG and JPEG on one medium cannot stand in for two files. */
 if((k&255u)==2u||(k&255u)==3u)
  for(i=0;i<dm.seen;i++)if(dm.key[i]==(k^1u))return DN_DUP;
 if(dm.seen>=DM_MAX_FILES)return dn_foreign(&dm.ctl,dm.txn);
 dm.key[dm.seen++]=k;
 if(dm.seen<dm.expect)return DN_OK;               /* more files expected for this frame */
 rc=dn_written(&dm.ctl,dm.txn,name);
 for(i=0;i<dm.seen;i++)dm.last_key[i]=dm.key[i];
 dm.last_n=dm.seen;
 dm_clear_shot();
 return rc;
}
int dof_menu_persist_save(void){
 if(!dm.done)dof_menu_init();
 if(!dm.src||!dm.src->save_image)return DN_NOBACKEND;
 struct dn_image img;
 dn_save_image(&dm.ctl,&img);
 return dm.src->save_image(&img)?DN_INTERNAL:DN_OK;
}
int dof_menu_persist_load(void){
 if(!dm.done)dof_menu_init();
 if(!dm.src||!dm.src->load_image)return DN_NOBACKEND;
 struct dn_image img;
 if(dm.src->load_image(&img))return DN_INTERNAL;
 int rc=dn_load_image(&dm.ctl,&img);
 if(rc)return rc;
 dm.txn=0;dm.last_capture=0;dm.last_n=0;dm_clear_shot();
 dm.recovered=dm.ctl.phase==DN_RECOVERED;
 return DN_OK;
}
int dof_menu_restore_user(void){
 if(!dm.done)dof_menu_init();
 if(!dm.src)return DN_NOBACKEND;
 int rc=dn_restore_user(&dm.ctl,dm.ctl.txn);
 if(rc)return rc;
 if(dm.ctl.pending)dm.blocked=1;   /* the frame in flight at power loss was never confirmed */
 return DN_OK;
}
int dof_menu_clear(void){
 if(!dm.done)dof_menu_init();
 if(!dm.src)return DN_NOBACKEND;
 if(dm.ctl.phase==DN_LOCKED){
  int rc=dn_recover(&dm.ctl,dm.ctl.txn);          /* needs proof: saved prefix active */
  if(rc)return rc;
  dn_drop_pending(&dm.ctl,dm.ctl.txn);            /* the failed window's frame is abandoned */
  dm.txn=0;dm_clear_shot();dm.blocked=0;
  return DN_OK;
 }
 if(!dm.blocked)return DN_STATE;
 if(dm.capture||dm.ctl.pending){
  if(!dm.recovered)return DN_BUSY;                /* live frame: wait for its files */
  dn_drop_pending(&dm.ctl,dm.ctl.txn);            /* power loss: caller acknowledges */
  dm_clear_shot();
 }
 char buf[DN_PFX_LEN+1];
 if(dm.src->verify_prefix(buf)||buf[0]!=dm.ctl.saved[0]||buf[1]!=dm.ctl.saved[1]
   ||buf[2]!=dm.ctl.saved[2])return DN_VERIFY;
 dm.blocked=0;dm.txn=0;
 return DN_OK;
}
void dof_menu_progress(uint32_t*expect,uint32_t*seen,uint32_t*capture){
 if(expect)*expect=dm.expect;
 if(seen)*seen=dm.seen;
 if(capture)*capture=dm.capture;
}
const char *dof_menu_reason(void){return dm_reason;}
void dof_menu_status(struct dn_status*s){if(s)dn_report(&dm.ctl,s);}
