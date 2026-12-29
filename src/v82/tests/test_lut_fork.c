#define _GNU_SOURCE
#include <assert.h>
#include <stdio.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <unistd.h>
#include <sched.h>
#include "lut_watch.h"

int main(void){
 alarm(20);
 struct lb_wshare *w=mmap(0,4096,PROT_READ|PROT_WRITE,MAP_ANONYMOUS|MAP_SHARED,-1,0);
 assert(w!=MAP_FAILED);
 uint32_t table[LB_POINTS];
 const unsigned rounds=20000;
 pid_t pid=fork();assert(pid>=0);
 if(!pid){
  uint32_t interval=0,seq=0,accepted=0;
  for(;;){
   if(!lw_snapshot(w,table,&interval,&seq)||!seq||seq==LW_GET(&w->applied))continue;
   if(interval!=seq/2u)_exit(1);
   for(unsigned i=0;i<LB_POINTS;i++)if(table[i]!=interval*1000u+i)_exit(2);
   ++accepted;LW_SET(&w->applied,seq);
   if(interval==rounds)_exit(accepted>=100?0:3);
  }
 }
 for(unsigned n=1;n<=rounds;n++){
  for(unsigned i=0;i<LB_POINTS;i++)table[i]=n*1000u+i;
  lw_publish(w,table,n);
  /* Force at least 100 verified handovers while allowing racing updates. */
  if(n!=rounds&&!(n%200u))while(LW_GET(&w->applied)!=n*2u){
   assert(waitpid(pid,0,WNOHANG)==0);
   sched_yield();
  }
 }
 int status=0;assert(waitpid(pid,&status,0)==pid&&WIFEXITED(status)&&!WEXITSTATUS(status));
 assert(LW_GET(&w->applied)==rounds*2u);
 assert(!munmap(w,4096));puts("20000 publications across fork, complete snapshots and final generation verified");
}
