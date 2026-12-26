/* Host unit test for the read-only /proc/net logger parsers (netlog_parse.h). No camera, no syscalls. */
#include <stdio.h>
#include <string.h>
#include "../menu-ui/netlog_parse.h"

static int fails;
#define CHECK(c) do{ if(!(c)){ printf("FAIL %s:%d %s\n", __FILE__, __LINE__, #c); fails++; } }while(0)

int main(void){
 char tcp[] =
  "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n"
  "   0: 0100007F:3D7C 00000000:0000 0A 00000000:00000000 00:00000000 00000000     0        0 12345 1 00000000 100 0 0 10 0\n"
  "   1: 00000000:1F90 00000000:0000 0A 00000000:00000000 00:00000000 00000000     0        0 12346 1 00000000 100 0 0 10 0\n"
  "   2: 0100007F:8000 0100007F:9000 01 00000000:00000000 00:00000000 00000000     0        0 12347 1 00000000 100 0 0 10 0\n";
 uint32_t ports[8]; unsigned nl = 0, h = 0; uint32_t sig = 0;
 nl_scan_tcp(tcp, ports, 8, &nl, &h, &sig);
 CHECK(nl == 2);
 CHECK(h == 1);
 CHECK(ports[0] == 0x3D7Cu);
 CHECK(ports[1] == 0x1F90u);

 char empty[] = "  sl  local_address rem_address   st tx_queue rx_queue tr tm->when retrnsmt   uid  timeout inode\n";
 nl = 9; h = 9; sig = 9;
 nl_scan_tcp(empty, ports, 8, &nl, &h, &sig);
 CHECK(nl == 0);
 CHECK(h == 0);

 char noptp[] =
  "  sl  local_address rem_address   st\n"
  "   0: 00000000:1F90 00000000:0000 0A x\n";
 nl = 0; h = 9;
 nl_scan_tcp(noptp, ports, 8, &nl, &h, &sig);
 CHECK(nl == 1);
 CHECK(h == 0);
 CHECK(ports[0] == 0x1F90u);

 CHECK(nl_scan_dev("Inter-|   Receive ...\n  face |bytes ...\n    lo: 1 2 3\n wlan0: 9 9 9\n") == 1);
 CHECK(nl_scan_dev("    lo: 1 2 3\n  tunl0: 0 0 0\n") == 0);
 CHECK(nl_hex("3D7C") == 0x3D7Cu);
 CHECK(nl_hex("1f90") == 0x1F90u);

 printf("test_netlog %s\n", fails ? "FAIL" : "ok");
 return fails ? 1 : 0;
}
