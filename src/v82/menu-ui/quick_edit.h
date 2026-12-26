/* The nine quick-page cells as a runtime table: which item each cell shows, how it is stored in a small file, how an item is put into a cell.
 * Pure data logic, no camera calls (host test: tests/test_quick_edit.c). */
#ifndef A7_QUICK_EDIT_H
#define A7_QUICK_EDIT_H
#include <stdint.h>
#include "v7_menu_data.h"

#define QE_BYTES (8u + 4u * V7_QUICK_COUNT)   /* magic "QK01", one stable item id (v7_item_id) per cell, checksum */
extern uint16_t a7_quick_idx[V7_QUICK_COUNT]; /* item index shown in each cell; call qe_defaults() before first use */
void qe_defaults(void);                       /* the table of the exported data (v7_quick) */
unsigned qe_encode(uint8_t out[QE_BYTES]);    /* returns QE_BYTES */
int qe_decode(const uint8_t *in, unsigned n); /* 1: table replaced; 0: rejected (size, magic, checksum, unknown or repeated id), table untouched */
void qe_place(unsigned cell, unsigned item);  /* item into cell; an item that already sits in another cell swaps places with it, so no item shows twice */
int qe_is_default(void);
#endif
