/* Host-side sanity check for the generated v7 native menu tables. */
#include "v7_menu_data.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void) {
    assert(V7_CAT_COUNT == 5);
    assert(V7_GROUP_COUNT == 28);
    assert(V7_ITEM_COUNT == 213);
    assert(V7_QUICK_COUNT == 9);   /* 3 x 3 quick page */
    assert(V7_OPTION_COUNT > 500);
    for (int c = 0; c < V7_CAT_COUNT; c++) {
        const struct v7_cat *x = &v7_cats[c];
        assert(x->z && x->gcount >= 4 && x->gcount <= 7);
        assert(x->gfirst + x->gcount <= V7_GROUP_COUNT);
    }
    int enums = 0, actions = 0, exts = 0;
    for (int g = 0; g < V7_GROUP_COUNT; g++) {
        const struct v7_group *x = &v7_groups[g];
        assert(x->z && x->icount > 0);
        assert(x->ifirst + x->icount <= V7_ITEM_COUNT);
        for (int i = x->ifirst; i < x->ifirst + x->icount; i++) {
            const struct v7_item *r = &v7_items[i];
            assert(r->z && r->kind <= 2);
            assert(r->ofirst + r->ocount <= V7_OPTION_COUNT);
            if (r->ocount) assert(r->value < r->ocount);
            if (r->kind == 1) enums++;
            else if (r->kind == 2) exts++;
            else actions++;
        }
    }
    assert(exts == 12 && enums > 100);
    /* round 3: tab order, plain names, one-line descriptions (hint row: 20 full-width characters = 60 bytes, set_text takes 63) */
    assert(!strcmp(v7_cats[0].z, "拍摄") && !strcmp(v7_cats[2].z, "播放") && !strcmp(v7_cats[3].z, "连接"));
    assert(!strcmp(v7_items[v7_quick[0].idx].z, "照片格式"));
    for (int i = 0; i < V7_ITEM_COUNT; i++) {
        assert(v7_item_desc[i] && strlen(v7_item_desc[i]) <= 60 && strlen(v7_items[i].z) <= 40);
    }
    for (int q = 0; q < V7_QUICK_COUNT; q++) {
        assert(v7_quick[q].idx < V7_ITEM_COUNT);
        assert(v7_quick[q].kind == v7_items[v7_quick[q].idx].kind);
    }
    printf("v7_menu_data ok: %d cats, %d groups, %d items (%d enum, %d action, %d EXT), %d options, %d quick\n",
           V7_CAT_COUNT, V7_GROUP_COUNT, V7_ITEM_COUNT, enums, actions, exts, V7_OPTION_COUNT, V7_QUICK_COUNT);
    return 0;
}
