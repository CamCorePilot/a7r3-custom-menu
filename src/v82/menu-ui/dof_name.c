#include "dof_name.h"
/* Fail-closed offline state machine; see dof_name.h for the evidence basis
 * and the contract of every entry point. No libc, no I/O, no device access. */
static void target(const struct dn_control*c,char p[4]){
 p[0]='D';p[1]='O';p[2]='F';p[3]=0;
 if(c->flags&DN_F_NUMBERED){p[1]='0'+c->group/10;p[2]='0'+c->group%10;}
}
static int matches(const char*a,const char*b){
 return a[0]==b[0]&&a[1]==b[1]&&a[2]==b[2];
}
static int ext_eq(const char*a,const char*b){
 while(*b){
  char v=*a++;
  if(v>='a'&&v<='z')v-=32;
  if(v!=*b++)return 0;
 }
 return !*a;
}
static int dn_char_ok(char c){return (c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_';}
int dn_prefix_ok(const char*p){
 if(!p)return 0;
 if(p[0]=='_'||!dn_char_ok(p[0]))return 0;
 if(!dn_char_ok(p[1])||!dn_char_ok(p[2]))return 0;
 return 1;
}
/* Adobe RGB marks the filename, not the saved three-character prefix. */
static const char *file_prefix(const char *n){return n && *n=='_' ? n+1 : n;}
int dn_name_ok(const char*n,uint32_t*out){
 n=file_prefix(n);
 if(!n||!dn_prefix_ok(n))return 0;
 if(n[DN_PFX_LEN]=='\0'||n[DN_PFX_LEN]=='.')return 0;   /* digits required */
 uint32_t v=0;uint32_t i=DN_PFX_LEN;
 for(;n[i];i++){
  if(n[i]=='.'){
   const char*e=n+i+1;
   if(!ext_eq(e,"ARW")&&!ext_eq(e,"JPG")&&!ext_eq(e,"JPEG"))return 0;
   break;
  }               /* extension suffix */
  if(n[i]<'0'||n[i]>'9')return 0;
  v=v*10u+(uint32_t)(n[i]-'0');
  if(v>DN_SERIAL_MAX)return 0;                           /* value range, width unasserted */
 }
 if(i==DN_PFX_LEN||v<1u||v>DN_SERIAL_MAX)return 0;
 if(out)*out=v;
 return 1;
}
static void dn_lock(struct dn_control*c,uint32_t why){
 c->error=why?why:DN_INTERNAL;c->phase=DN_LOCKED;
}
/* Prove the saved user prefix is active again; result is ignored by the
 * caller because the machine locks on any doubt regardless. */
static void dn_try_restore(struct dn_control*c){
 char buf[DN_PFX_LEN+1];
 if(!c->be||!c->be->set_prefix||!c->be->verify_prefix)return;
 if(!c->be->set_prefix(c->saved))c->be->verify_prefix(buf);
}
static void dn_mix(uint32_t*crc,uint32_t v){*crc=(*crc<<7)^(*crc>>25)^v;}
static uint32_t dn_crc(const struct dn_image*m){
 uint32_t c=0x9E3779B9u;
 dn_mix(&c,m->txn);dn_mix(&c,m->group);dn_mix(&c,m->next_serial);dn_mix(&c,m->pending);
 dn_mix(&c,m->shots);dn_mix(&c,m->error);dn_mix(&c,m->flags);dn_mix(&c,m->saved_ok);
 dn_mix(&c,m->phase);dn_mix(&c,(uint32_t)m->saved[0]);dn_mix(&c,(uint32_t)m->saved[1]);dn_mix(&c,(uint32_t)m->saved[2]);
 dn_mix(&c,(uint32_t)m->saved[3]);dn_mix(&c,m->pad);
 return c;
}
void dn_init(struct dn_control*c,const struct dn_backend*be){
 if(!c)return;
 c->txn=0;c->group=0;c->next_serial=0;c->pending=0;c->shots=0;c->error=0;c->flags=0;c->saved_ok=0;
 c->saved[0]=c->saved[1]=c->saved[2]='\0';c->saved[3]='\0';
 c->phase=DN_OFF;c->be=be;
}
static int begin(struct dn_control*c,uint32_t txn,const char*user,uint32_t start,unsigned mode){
 if(!c||!txn)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 if(c->phase!=DN_OFF&&c->phase!=DN_IDLE&&c->phase!=DN_RESTORED)return DN_BUSY;
 if(!dn_prefix_ok(user))return DN_BADPREFIX;
 if(start<1u||start>DN_SERIAL_MAX)return DN_RANGE;
 if(c->pending)return DN_BUSY;
 if(!c->be||!c->be->set_prefix||!c->be->verify_prefix)return DN_NOBACKEND;   /* unavailable: fail closed */
 c->saved[0]=user[0];c->saved[1]=user[1];c->saved[2]=user[2];c->saved[3]='\0';
 c->saved_ok=1;c->txn=txn;c->next_serial=start;c->pending=0;c->error=0;c->shots=0;
 /* Reuse the reserved group until a frame is confirmed. */
 if(!(c->flags&DN_F_RESERVED))c->group=c->group>=DN_GROUP_MAX?1u:c->group+1u;
 c->flags=mode|DN_F_RESERVED;
 char prefix[4];target(c,prefix);
 c->phase=DN_SAVED;
 if(c->be->set_prefix(prefix)){dn_try_restore(c);dn_lock(c,DN_INTERNAL);return DN_INTERNAL;}
 c->phase=DN_REQUESTED;
 return DN_OK;
}
int dn_enable(struct dn_control*c,uint32_t txn,const char user[DN_PFX_LEN],uint32_t start){
 return begin(c,txn,user,start,0);
}
int dn_enable_numbered(struct dn_control*c,uint32_t txn,const char*user,uint32_t start){
 return begin(c,txn,user,start,DN_F_NUMBERED);
}
int dn_verify(struct dn_control*c,uint32_t txn){
 char buf[DN_PFX_LEN+1];
 if(!c)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 if(txn!=c->txn)return DN_STALE;
 if(c->phase!=DN_REQUESTED)return DN_STATE;
 if(!c->be||!c->be->verify_prefix)return DN_NOBACKEND;
 char prefix[4];target(c,prefix);
 if(c->be->verify_prefix(buf)||!matches(buf,prefix)){
  dn_try_restore(c);dn_lock(c,DN_VERIFY);return DN_VERIFY;
 }
 c->phase=DN_VERIFIED;   /* first-shot preparation proven */
 return DN_OK;
}
static int close_error(struct dn_control*c,int reason){
 /* Never overwrite a later user setting for a late notification. */
 if(c->phase==DN_OPEN||c->phase==DN_VERIFIED)dn_try_restore(c);
 dn_lock(c,reason);
 return reason;
}
int dn_shoot(struct dn_control*c,uint32_t txn,uint32_t*serial){
 if(!c||!serial)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 if(txn!=c->txn)return DN_STALE;
 if(c->phase!=DN_VERIFIED&&c->phase!=DN_OPEN)return DN_STATE;  /* unproven: no frame */
 if(c->pending)return DN_BUSY;
 if(c->next_serial>DN_SERIAL_MAX)return close_error(c,DN_RANGE);
 c->pending=c->next_serial;   /* reservation only; dn_written consumes it */
 c->phase=DN_OPEN;
 *serial=c->pending;
 return DN_OK;
}
int dn_written(struct dn_control*c,uint32_t txn,const char*name){
 uint32_t serial=0;
 if(!c||!name)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 if(txn!=c->txn)return DN_STALE;
 if(!c->pending)return DN_DUP;
 char prefix[4];target(c,prefix);
 if(!dn_name_ok(name,&serial)||!matches(file_prefix(name),prefix)||serial!=c->pending)
  return close_error(c,DN_NAME);
 if(c->phase!=DN_VERIFIED&&c->phase!=DN_OPEN&&c->phase!=DN_CLOSING&&c->phase!=DN_RESTORED
   &&!(c->phase==DN_IDLE&&c->pending))return DN_STATE;
 c->flags&=~(DN_F_RESERVED|DN_F_INFLIGHT);c->shots++;c->pending=0;c->next_serial++;
 if(c->phase==DN_CLOSING||c->phase==DN_RESTORED||c->phase==DN_IDLE)c->flags|=DN_F_LATE;
 if(c->next_serial>DN_SERIAL_MAX)return close_error(c,DN_RANGE);
 return DN_OK;
}
int dn_check(struct dn_control*c,uint32_t txn,const char*name){
 uint32_t serial=0;
 if(!c||!name)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 if(txn!=c->txn)return DN_STALE;
 if(!c->pending)return DN_DUP;
 char prefix[4];target(c,prefix);
 if(!dn_name_ok(name,&serial)||!matches(file_prefix(name),prefix)||serial!=c->pending)
  return close_error(c,DN_NAME);
 return DN_OK;
}
int dn_foreign(struct dn_control*c,uint32_t txn){
 if(!c)return DN_STALE;
 if(txn!=c->txn)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 if(c->phase!=DN_SAVED&&c->phase!=DN_REQUESTED&&c->phase!=DN_VERIFIED&&c->phase!=DN_OPEN)
  return DN_STATE;
 return close_error(c,DN_FOREIGN);
}
int dn_yield(struct dn_control*c,uint32_t txn){
 if(!c)return DN_STALE;
 if(txn!=c->txn)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 c->error=DN_FOREIGN;c->pending=0;c->flags&=~(DN_F_RESERVED|DN_F_INFLIGHT);
 c->phase=DN_IDLE;   /* window dropped without touching the setting */
 return DN_FOREIGN;
}
int dn_drop_pending(struct dn_control*c,uint32_t txn){
 if(!c)return DN_STALE;
 if(txn!=c->txn)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 if(!c->pending)return DN_STATE;
 c->pending=0;c->flags&=~(DN_F_INFLIGHT|DN_F_RESERVED);
 return DN_OK;
}
static int dn_close(struct dn_control*c,uint32_t txn){
 if(!c)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 if(txn!=c->txn)return DN_STALE;
 /* ds_finish is the sole complete restore hook (report 02): converge from
 * every open phase, including SAVED/REQUESTED, so cancel right after enable
 * still proves the user prefix back; never leave a half-open window. */
 if(c->phase!=DN_SAVED&&c->phase!=DN_REQUESTED&&c->phase!=DN_VERIFIED&&c->phase!=DN_OPEN)return DN_STATE;
 if(c->pending)c->flags|=DN_F_INFLIGHT;   /* deferred write: not waited for */
 c->phase=DN_CLOSING;
 if(!c->be||!c->be->set_prefix||!c->be->verify_prefix){dn_lock(c,DN_NOBACKEND);return DN_NOBACKEND;}
 char buf[DN_PFX_LEN+1];
 if(c->be->set_prefix(c->saved)||c->be->verify_prefix(buf)
   ||buf[0]!=c->saved[0]||buf[1]!=c->saved[1]||buf[2]!=c->saved[2]){
  dn_lock(c,DN_VERIFY);return DN_VERIFY;
 }
 c->phase=DN_RESTORED;
 return DN_OK;
}
int dn_finish(struct dn_control*c,uint32_t txn){return dn_close(c,txn);}
int dn_cancel(struct dn_control*c,uint32_t txn){return dn_close(c,txn);}
int dn_restore_user(struct dn_control*c,uint32_t txn){
 char buf[DN_PFX_LEN+1];
 if(!c)return DN_STALE;
 if(c->phase==DN_LOCKED)return DN_ELOCK;
 if(txn!=c->txn)return DN_STALE;
 if(c->phase!=DN_RECOVERED)return DN_STATE;
 if(!c->saved_ok||!c->be||!c->be->set_prefix||!c->be->verify_prefix)return DN_NOBACKEND;
 if(c->be->set_prefix(c->saved)||c->be->verify_prefix(buf)
   ||buf[0]!=c->saved[0]||buf[1]!=c->saved[1]||buf[2]!=c->saved[2]){
  dn_lock(c,DN_VERIFY);return DN_VERIFY;
 }
 c->phase=DN_IDLE;
 return DN_OK;
}
int dn_recover(struct dn_control*c,uint32_t txn){
 char buf[DN_PFX_LEN+1];
 if(!c)return DN_STALE;
 if(c->phase!=DN_LOCKED)return DN_STATE;
 if(txn!=c->txn)return DN_STALE;
 if(!c->saved_ok||!c->be||!c->be->verify_prefix)return DN_NOBACKEND;
 if(c->be->verify_prefix(buf)||buf[0]!=c->saved[0]||buf[1]!=c->saved[1]||buf[2]!=c->saved[2])
  return DN_VERIFY;   /* lock stays until proof */
 c->error=0;c->phase=DN_IDLE;
 return DN_OK;
}
void dn_report(const struct dn_control*c,struct dn_status*s){
 if(!c||!s)return;
 s->phase=c->phase;s->txn=c->txn;s->group=c->group;s->next_serial=c->next_serial;
 s->pending=c->pending;s->shots=c->shots;s->error=c->error;s->flags=c->flags;s->saved_ok=c->saved_ok;
 s->saved[0]=c->saved[0];s->saved[1]=c->saved[1];s->saved[2]=c->saved[2];s->saved[3]=c->saved[3];
}
void dn_save_image(const struct dn_control*c,struct dn_image*m){
 if(!c||!m)return;
 m->magic=DN_IMAGE_MAGIC;m->txn=c->txn;m->group=c->group;m->next_serial=c->next_serial;
 m->pending=c->pending;m->shots=c->shots;m->error=c->error;m->flags=c->flags;m->saved_ok=c->saved_ok;
 m->saved[0]=c->saved[0];m->saved[1]=c->saved[1];m->saved[2]=c->saved[2];m->saved[3]=c->saved[3];
 m->phase=c->phase;m->pad=0;m->crc=dn_crc(m);
}
int dn_load_image(struct dn_control*c,const struct dn_image*m){
 if(!c||!m)return DN_STALE;
 if(m->magic!=DN_IMAGE_MAGIC||dn_crc(m)!=m->crc)return DN_INTERNAL;
 c->txn=m->txn;c->group=m->group;c->next_serial=m->next_serial;c->pending=m->pending;
 c->shots=m->shots;c->error=m->error;c->flags=m->flags;c->saved_ok=m->saved_ok;
 c->saved[0]=m->saved[0];c->saved[1]=m->saved[1];c->saved[2]=m->saved[2];c->saved[3]=m->saved[3];c->phase=m->phase;
 /* An active window at power-on is recovered fail-closed: never shoot before
 * the saved prefix is proven active again (dn_restore_user). */
 if(c->phase!=DN_LOCKED&&(c->phase==DN_SAVED||c->phase==DN_REQUESTED||c->phase==DN_VERIFIED
   ||c->phase==DN_OPEN||c->phase==DN_CLOSING))c->phase=DN_RECOVERED;
 return DN_OK;
}
