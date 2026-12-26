/* State of the option picker (the options of one enum item shown as list rows): which item, how many options, which one is highlighted, which one is the
 * first visible row. Pure logic, no camera calls (host test: tests/test_option_pick.c); product.c drives it, graphics.c draws it. */
#ifndef A7_OPTION_PICK_H
#define A7_OPTION_PICK_H
#include <stdint.h>

#define PK_ROWS 7   /* option rows on one page = A7_LIST_ROWS (graphics.c asserts it) */
struct a7_pick {
    unsigned on, item, n, cur, top;   /* picker is up; its item; option count; highlighted option; option of the first visible row */
    uint8_t blocked[PK_ROWS];         /* per visible row: the camera cannot be set to this option (product.c fills it before every draw) */
};
extern struct a7_pick a7_pick;

int pk_open(unsigned item, unsigned n, unsigned cur);   /* highlight on option cur (cur >= n: the first one); 0 and stays closed when n == 0 */
void pk_close(void);
unsigned pk_rows(void);   /* option rows on the visible page (0 when closed) */
void pk_step(int d);      /* highlight one option up (d < 0) or down (d > 0), wrapping around the ends */
void pk_page(int d);      /* one page up / down, stops at the ends */
int pk_row(unsigned r);   /* highlight visible row r; 0 when that row is empty */
#endif
