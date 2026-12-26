#ifndef A7_NETLOG_PARSE_H
#define A7_NETLOG_PARSE_H
#include <stdint.h>
/* Pure parsers for the read-only /proc/net logger (A7_NET_LOG). No syscalls here so the
 * scan logic can be unit-tested on the host; product.c supplies the raw-syscall reader. */
static uint32_t nl_hex(const char*p){uint32_t v=0;for(unsigned i=0;i<4;i++){char c=p[i];uint32_t d;if(c>='0'&&c<='9')d=(uint32_t)(c-'0');else if(c>='a'&&c<='f')d=(uint32_t)(c-'a'+10);else if(c>='A'&&c<='F')d=(uint32_t)(c-'A'+10);else return 0xffffffffu;v=(v<<4)|d;}return v;}
/* buf is modified in place (tokenised). Counts LISTEN (st 0A) sockets, collects up to cap local
 * ports, flags 15740 (0x3D7C), and folds a signature over the ports. */
static void nl_scan_tcp(char*buf,uint32_t*ports,unsigned cap,unsigned*nlisten,unsigned*has15740,uint32_t*sig){
 unsigned np=0,nl=0,h=0;uint32_t sg=0;
 char*line=buf;unsigned lineno=0;
 while(line&&*line){
  char*nlq=0;for(char*q=line;*q;q++)if(*q=='\n'){nlq=q;break;}
  if(nlq)*nlq=0;
  if(lineno++){
   char*f[8];unsigned nf=0;char*tok=line;
   while(*tok&&nf<8){while(*tok==' '||*tok=='\t')tok++;if(!*tok)break;f[nf++]=tok;while(*tok&&*tok!=' '&&*tok!='\t')tok++;if(*tok)*tok++=0;}
   if(nf>=4&&f[3][0]=='0'&&f[3][1]=='A'){
    nl++;
    char*colon=0;for(char*q=f[1];*q;q++)if(*q==':'){colon=q;break;}
    uint32_t port=colon?nl_hex(colon+1):0xffffffffu;
    if(port==0x3D7Cu)h=1;
    sg=sg*31u+port;
    if(np<cap)ports[np++]=port;
   }
  }
  line=nlq?nlq+1:0;
 }
 *nlisten=nl;*has15740=h;*sig=sg;
}
static uint32_t nl_scan_dev(const char*buf){for(const char*q=buf;*q;q++)if(q[0]=='w'&&q[1]=='l'&&q[2]=='a'&&q[3]=='n')return 1;return 0;}
#endif
