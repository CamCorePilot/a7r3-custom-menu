# -*- coding: utf-8 -*-
"""Export the v7 menu (layout + settings + current values) as plain C tables for the native module.

Output: src/a7r3-native-ui/menu-ui/v7_menu_data.{h,c}
Rules: ASCII identifiers, UTF-8 labels, stable indices; no heap, no libc beyond memcpy (static const tables).
"""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "src/a7r3-native-ui/menu-ui"
DATA = json.loads((HERE / "v5_data.json").read_text(encoding="utf-8"))
LAY = json.loads((HERE / "v7_layout.json").read_text(encoding="utf-8"))
EXT = json.loads((HERE / "v7_ext.json").read_text(encoding="utf-8"))
VIEWS = json.loads((HERE / "v7_action_views.json").read_text(encoding="utf-8"))   # round 2: item name -> registered stock view ("view/NAME") that opens the item's own page (emulator-verified)
TEXT = json.loads((HERE / "v7_text.json").read_text(encoding="utf-8"))   # round 3: "cat/group/original name" -> {"n": display name, "d": one-line description}, built by build_v7_text.py
ORDER = json.loads((HERE / "v7_order.json").read_text(encoding="utf-8"))   # round 3: approved tab / group / item order (stills photographer: frequent first)
SCHEMA = json.loads((HERE.parent / "tools/menu/settings_schema.json").read_text(encoding="utf-8"))
PROC = json.loads((HERE.parent / "tools/menu/proc_map.json").read_text(encoding="utf-8"))   # tools/menu/export_proc.py

# round 3: the camera refused a creative style picked from the Style Box part of the list (91 options = 13 base styles + 6 style boxes x 13, same names); the list keeps the base styles
OPT_LIMIT = {"CreativeStyle": 13}

# round 2 (3 x 3 quick page): file format, SteadyShot and creative style left the quick page, they stay in the lists
QUICK = ["DriveMode", "FocusMode", "FocusArea", "WhiteBalance", "ISOSensitivity", "MeteringMode",
         "SilentShutter", "@lut", "@dof"]   # 景深合成 stays with its original 各K张 options and hint

def apply_order(lay, order):
    """Reorder categories, groups and items; every original entry must appear exactly once."""
    named = {c["name"]: c for c in lay["cats"] if c["groups"]}
    assert sorted(order["cat_order"]) == sorted(named), "tab order does not list the categories"
    cats = []
    for cn in order["cat_order"]:
        gm = {g["name"]: g for g in named[cn]["groups"]}
        assert sorted(order["group_order"][cn]) == sorted(gm), "group order of " + cn
        groups = []
        for gn in order["group_order"][cn]:
            have = [it["z"] for it in gm[gn]["items"]]
            want = order["items"][cn + "/" + gn]
            assert len(set(have)) == len(have) and sorted(want) == sorted(have), "item order of %s/%s: %s" % (cn, gn, set(want) ^ set(have))
            by = {it["z"]: it for it in gm[gn]["items"]}
            groups.append(dict(gm[gn], items=[by[z] for z in want]))
        cats.append(dict(named[cn], groups=groups))
    return {"cats": cats}

LAY = apply_order(LAY, ORDER)

def item_id(cat, group, name):   # round 3: stable id of an item (FNV-1a of "category/group/original name"), the saved quick page stores these, not indices
    h = 0x811C9DC5
    for b in ("%s/%s/%s" % (cat, group, name)).encode("utf-8"):
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h

def cstr(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

cats, groups, items, opts, optvals, opthis, descs = [], [], [], [], [], [], []
fa_item = None
for ci, c in enumerate(LAY["cats"]):
    if not c["groups"]:
        continue
    gfirst, gcount = len(groups), len(c["groups"])
    for g in c["groups"]:
        ifirst, icount = len(items), len(g["items"])
        for it in g["items"]:
            k = it.get("key")
            ext = bool(it.get("ext"))
            ofirst = len(opts)
            procid, vals, his = -1, [], []
            if ext:
                labels = EXT[k]["opts"]
                value = 0   # every EXT item defaults to its first option (景深合成/原厂 = 关)
                vals = [-1] * len(labels)
                his = [-1] * len(labels)
            elif k and k in DATA["S"]:
                # every option keeps its own slot: option number n is the child order of the stock node, so the model value is vals[n-1]
                pm = PROC.get(k)
                procid = pm["procId"] if pm else -1
                cur = DATA["D"].get(k)
                labels, val = [], None
                for o in DATA["S"][k]["o"][:OPT_LIMIT.get(k, 10 ** 6)]:
                    n = int(o[0])
                    if str(n) == str(cur) and val is None:
                        val = len(labels)
                    labels.append(o[1])
                    vals.append(pm["vals"][n - 1] if pm and 0 < n <= len(pm["vals"]) else -1)
                    his.append(pm["his"][n - 1] if pm and 0 < n <= len(pm["his"]) else -1)
                value = val if val is not None else 0
                if k == "FocusArea":
                    # the camera keeps a second setting with the same name (AfAreaContrastdetectAF, process 252) that the stock menus use in AF-C; it has a sixth option, Lock-on AF
                    lab6 = next(s for s in SCHEMA if s["key"] == "AfAreaContrastdetectAF")["options"][5]["label"]["zh"]
                    labels.append(lab6); vals.append(-1); his.append(-1)
                    fa_item = len(items)
            else:
                labels, value = [], 0
            for lab in labels:
                opts.append(lab)
            optvals.extend(vals if vals else [-1] * len(labels))
            opthis.extend(his if his else [-1] * len(labels))
            tx = TEXT["%s/%s/%s" % (c["name"], g["name"], it["z"])]
            descs.append(tx["d"])
            items.append({"id": item_id(c["name"], g["name"], it["z"]), "z": tx["n"], "kind": 2 if ext else (1 if labels else 0), "proc": procid,
                          "ofirst": ofirst, "ocount": len(labels), "value": value, "ext": ext, "view": VIEWS.get(it["z"], "")})
        groups.append({"z": g["name"], "ifirst": ifirst, "icount": icount})
    cats.append({"z": c["name"], "icon": c.get("icon", ""), "gfirst": gfirst, "gcount": gcount})

quick = []
# quick slots reference items by key: resolve to item index
cat_items = []
for c in LAY["cats"]:
    for g in c["groups"]:
        for it in g["items"]:
            cat_items.append(it)
for k in QUICK:
    hit = next((ii for ii, it in enumerate(cat_items) if it.get("key") == k), None)
    if hit is None and k in DATA["S"]:  # v5 key differs from the menu item's linked key (e.g. StillSteadyShot)
        hit = next((ii for ii, it in enumerate(cat_items) if it["z"] == DATA["S"][k]["z"]), None)
    if hit is None:
        raise SystemExit("quick key not found: " + k)
    quick.append({"kind": items[hit]["kind"], "idx": hit})

h = []
h.append("/* generated by ui_prototype/export_native_data.py -- do not edit */")
h.append("#ifndef A7_V7_MENU_DATA_H\n#define A7_V7_MENU_DATA_H\n#include <stdint.h>")
h.append("#define V7_CAT_COUNT %d\n#define V7_GROUP_COUNT %d\n#define V7_ITEM_COUNT %d\n#define V7_OPTION_COUNT %d\n#define V7_QUICK_COUNT %d"
         % (len(cats), len(groups), len(items), len(opts), len(quick)))
h.append("struct v7_cat { const char *z; const char *icon; uint16_t gfirst, gcount; };")
h.append("struct v7_group { const char *z; uint16_t ifirst, icount; };")
h.append("/* kind: 0 action (open stock page), 1 enum, 2 EXT feature */")
h.append("struct v7_item { const char *z; uint16_t ofirst, ocount; int16_t value; uint8_t kind, ext; };")
h.append("struct v7_quick { uint8_t kind; uint16_t idx; };")
h.append("extern const struct v7_cat v7_cats[V7_CAT_COUNT];")
h.append("extern const struct v7_group v7_groups[V7_GROUP_COUNT];")
h.append("extern const struct v7_item v7_items[V7_ITEM_COUNT];")
h.append("extern const char *const v7_options[V7_OPTION_COUNT];")
h.append("extern const struct v7_quick v7_quick[V7_QUICK_COUNT];")
h.append("/* model ids of the stock settings: procId per item (-1 = not a stock enum), procVal per option (parallel to v7_options) */")
h.append("extern const int16_t v7_proc_id[V7_ITEM_COUNT];")
h.append("extern const uint32_t v7_item_id[V7_ITEM_COUNT];   /* stable id per item: FNV-1a of category/group/original name, survives re-ordering and renaming */")
h.append("extern const char *const v7_item_desc[V7_ITEM_COUNT];   /* one-line description of the item for the hint row (at most 20 full-width characters, empty = none) */")
h.append("extern const char *const v7_item_view[V7_ITEM_COUNT];   /* registered stock view (\"view/NAME\") that opens the item's own page, 0 = none (the stock menu is opened instead) */")
FA = PROC["AfAreaContrastdetectAF"]
fa_lo, fa_hi = FA["vals"][:6], FA["his"][:6]
fa_wr = [(-1 if i == 5 else (fa_lo[i] + 1 if fa_hi[i] > fa_lo[i] else fa_lo[i])) for i in range(6)]
assert fa_item is not None
h.append("#define V7_FA_ITEM %d   /* focus area: process 252 tables below are used in AF-C */" % fa_item)
h.append("extern const int32_t v7_fa_lo[6], v7_fa_hi[6], v7_fa_wr[6];")
h.append("extern const int32_t v7_optval[V7_OPTION_COUNT];")
h.append("extern const int32_t v7_opthi[V7_OPTION_COUNT];   /* end of the value range of an option (== v7_optval when single) */")
h.append("#endif")

c = []
c.append('#include "v7_menu_data.h"')
c.append("const struct v7_cat v7_cats[V7_CAT_COUNT]={")
for x in cats:
    c.append(" {%s,%s,%d,%d}," % (cstr(x["z"]), cstr(x["icon"]), x["gfirst"], x["gcount"]))
c.append("};")
c.append("const struct v7_group v7_groups[V7_GROUP_COUNT]={")
for x in groups:
    c.append(" {%s,%d,%d}," % (cstr(x["z"]), x["ifirst"], x["icount"]))
c.append("};")
c.append("const struct v7_item v7_items[V7_ITEM_COUNT]={")
for x in items:
    c.append(" {%s,%d,%d,%d,%d,%d}," % (cstr(x["z"]), x["ofirst"], x["ocount"], x["value"], x["kind"], 1 if x["ext"] else 0))
c.append("};")
c.append("const char *const v7_options[V7_OPTION_COUNT]={")
for x in opts:
    c.append(" %s," % cstr(x))
c.append("};")
c.append("const char *const v7_item_view[V7_ITEM_COUNT]={")
for x in items:
    c.append(" %s," % (cstr(x["view"]) if x["view"] else "0"))
c.append("};")
c.append("const uint32_t v7_item_id[V7_ITEM_COUNT]={")
for x in items:
    c.append(" 0x%08xu," % x["id"])
c.append("};")
c.append("const char *const v7_item_desc[V7_ITEM_COUNT]={")
for x in descs:
    c.append(" %s," % cstr(x))
c.append("};")
c.append("const int16_t v7_proc_id[V7_ITEM_COUNT]={")
for x in items:
    c.append(" %d," % x["proc"])
c.append("};")
c.append("const int32_t v7_optval[V7_OPTION_COUNT]={")
for x in optvals:
    c.append(" %d," % x)
c.append("};")
c.append("const int32_t v7_fa_lo[6]={%s};" % ",".join(map(str, fa_lo)))
c.append("const int32_t v7_fa_hi[6]={%s};" % ",".join(map(str, fa_hi)))
c.append("const int32_t v7_fa_wr[6]={%s};" % ",".join(map(str, fa_wr)))
c.append("const int32_t v7_opthi[V7_OPTION_COUNT]={")
for x in opthis:
    c.append(" %d," % x)
c.append("};")
c.append("const struct v7_quick v7_quick[V7_QUICK_COUNT]={")
for x in quick:
    c.append(" {%d,%d}," % (x["kind"], x["idx"]))
c.append("};")

assert len({x["id"] for x in items}) == len(items), "item ids are not unique"
(OUT / "v7_menu_data.h").write_text("\n".join(h) + "\n", encoding="utf-8", newline="\n")
(OUT / "v7_menu_data.c").write_text("\n".join(c) + "\n", encoding="utf-8", newline="\n")
print("cats %d groups %d items %d options %d quick %d" % (len(cats), len(groups), len(items), len(opts), len(quick)))
print("wrote", OUT / "v7_menu_data.h", "and .c")
