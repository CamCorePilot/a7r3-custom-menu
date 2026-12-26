/* Host-side check of the option picker's list logic (menu-ui/option_pick.c). */
#include "option_pick.h"
#include <assert.h>
#include <stdio.h>

static void sane(void) {   /* invariants after every operation */
    assert(a7_pick.on && a7_pick.n);
    assert(a7_pick.cur < a7_pick.n);
    assert(a7_pick.top + (a7_pick.n > PK_ROWS ? PK_ROWS : a7_pick.n) <= a7_pick.n);   /* a full page, or everything */
    assert(a7_pick.cur >= a7_pick.top && a7_pick.cur < a7_pick.top + PK_ROWS);
    assert(pk_rows() >= 1 && pk_rows() <= PK_ROWS && a7_pick.top + pk_rows() <= a7_pick.n);
}

int main(void) {
    /* no options: stays closed */
    assert(!pk_open(5, 0, 0) && !a7_pick.on && pk_rows() == 0);
    pk_step(1); pk_page(1); assert(!pk_row(0));   /* closed: nothing moves */

    /* more options than rows: the current one sits in the middle, near the ends the page stops at the list end */
    assert(pk_open(7, 35, 10)); sane();
    assert(a7_pick.item == 7 && a7_pick.cur == 10 && a7_pick.top == 7 && pk_rows() == PK_ROWS);
    assert(pk_open(7, 35, 1)); assert(a7_pick.cur == 1 && a7_pick.top == 0);
    assert(pk_open(7, 35, 34)); sane(); assert(a7_pick.top == 28 && a7_pick.cur == 34);
    assert(pk_open(7, 35, 99)); assert(a7_pick.cur == 0 && a7_pick.top == 0);   /* unknown current value: first option */

    /* step wraps around both ends and scrolls only when the highlight leaves the page */
    assert(pk_open(1, 17, 0));
    pk_step(-1); sane(); assert(a7_pick.cur == 16 && a7_pick.top == 10);
    pk_step(1); sane(); assert(a7_pick.cur == 0 && a7_pick.top == 0);
    for (int i = 0; i < 6; i++) { pk_step(1); sane(); }
    assert(a7_pick.cur == 6 && a7_pick.top == 0);
    pk_step(1); sane(); assert(a7_pick.cur == 7 && a7_pick.top == 1);

    /* page jumps move page and highlight together and stop at the ends */
    assert(pk_open(2, 91, 0));
    pk_page(1); sane(); assert(a7_pick.top == 7 && a7_pick.cur == 7);
    for (int i = 0; i < 20; i++) { pk_page(1); sane(); }
    assert(a7_pick.top == 84 && a7_pick.cur == 90);
    pk_page(-1); sane(); assert(a7_pick.top == 77 && a7_pick.cur == 83);
    for (int i = 0; i < 20; i++) { pk_page(-1); sane(); }
    assert(a7_pick.top == 0 && a7_pick.cur == 0);

    /* a list that fits on one page: no scrolling, page keys jump to the ends */
    assert(pk_open(3, 5, 2)); sane(); assert(a7_pick.top == 0 && pk_rows() == 5);
    pk_page(1); sane(); assert(a7_pick.cur == 4 && a7_pick.top == 0);
    pk_page(-1); sane(); assert(a7_pick.cur == 0);
    assert(pk_open(3, 1, 0)); pk_step(1); assert(a7_pick.cur == 0); pk_step(-1); assert(a7_pick.cur == 0);

    /* touch: a visible row becomes the highlight, an empty one does nothing */
    assert(pk_open(4, 9, 8)); sane(); assert(a7_pick.top == 2 && pk_rows() == 7);
    assert(pk_row(0) && a7_pick.cur == 2);
    assert(pk_row(6) && a7_pick.cur == 8);
    assert(!pk_row(7) && a7_pick.cur == 8);
    assert(pk_open(4, 3, 0)); assert(pk_row(2) && a7_pick.cur == 2); assert(!pk_row(3) && a7_pick.cur == 2);

    /* any mix of operations keeps the invariants (n from 1 to 100) */
    for (unsigned n = 1; n <= 100; n++) {
        unsigned seed = n * 2654435761u;
        assert(pk_open(0, n, n / 2));
        for (int i = 0; i < 200; i++) {
            seed = seed * 1664525u + 1013904223u;
            switch ((seed >> 24) % 5) {
            case 0: pk_step(1); break;
            case 1: pk_step(-1); break;
            case 2: pk_page(1); break;
            case 3: pk_page(-1); break;
            default: pk_row((seed >> 16) % (PK_ROWS + 1)); break;
            }
            sane();
        }
    }

    pk_close(); assert(!a7_pick.on && pk_rows() == 0);
    puts("test_option_pick: ok");
    return 0;
}
