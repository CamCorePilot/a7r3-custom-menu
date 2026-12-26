#include "option_pick.h"

struct a7_pick a7_pick;

static unsigned last_top(void) { return a7_pick.n > PK_ROWS ? a7_pick.n - PK_ROWS : 0; }
static void follow(void) {   /* scroll just far enough that the highlight is on the page */
    if (a7_pick.cur < a7_pick.top) a7_pick.top = a7_pick.cur;
    else if (a7_pick.cur >= a7_pick.top + PK_ROWS) a7_pick.top = a7_pick.cur - (PK_ROWS - 1);
}

int pk_open(unsigned item, unsigned n, unsigned cur) {
    struct a7_pick z = {0};
    a7_pick = z;
    if (!n) return 0;
    a7_pick.on = 1; a7_pick.item = item; a7_pick.n = n;
    a7_pick.cur = cur < n ? cur : 0;
    a7_pick.top = a7_pick.cur > PK_ROWS / 2 ? a7_pick.cur - PK_ROWS / 2 : 0;   /* highlight in the middle of the page */
    if (a7_pick.top > last_top()) a7_pick.top = last_top();
    return 1;
}

void pk_close(void) { a7_pick.on = 0; }

unsigned pk_rows(void) {
    unsigned r;
    if (!a7_pick.on || a7_pick.top >= a7_pick.n) return 0;
    r = a7_pick.n - a7_pick.top;
    return r > PK_ROWS ? PK_ROWS : r;
}

void pk_step(int d) {
    if (!a7_pick.on) return;
    a7_pick.cur = (a7_pick.cur + (d > 0 ? 1u : a7_pick.n - 1u)) % a7_pick.n;
    follow();
}

void pk_page(int d) {
    unsigned last = last_top();
    if (!a7_pick.on) return;
    if (d > 0) {
        a7_pick.top = a7_pick.top + PK_ROWS > last ? last : a7_pick.top + PK_ROWS;
        a7_pick.cur = a7_pick.cur + PK_ROWS >= a7_pick.n ? a7_pick.n - 1 : a7_pick.cur + PK_ROWS;
    } else {
        a7_pick.top = a7_pick.top > PK_ROWS ? a7_pick.top - PK_ROWS : 0;
        a7_pick.cur = a7_pick.cur > PK_ROWS ? a7_pick.cur - PK_ROWS : 0;
    }
    follow();
}

int pk_row(unsigned r) {
    if (r >= pk_rows()) return 0;
    a7_pick.cur = a7_pick.top + r;
    return 1;
}
