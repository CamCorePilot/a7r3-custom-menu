# -*- coding: utf-8 -*-
"""Coverage check: every official menu entry (206) is in v7 exactly once, except the removed My Menu page."""
import json, re
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAT = json.loads((HERE / "catalog/cat_groups.json").read_text(encoding="utf-8"))
LAY = json.loads((HERE / "v7_layout.json").read_text(encoding="utf-8"))

SUFFIX = re.compile(r"[（(]\s*(静止影像|动态影像|still image|movie)\s*[)）]\s*$")
short = lambda zh: SUFFIX.sub("", zh or "").strip() or (zh or "")

expected, mymenu = Counter(), []
for c in CAT:
    for it in c.get("items") or []:
        if c.get("e") == "My Menu":
            mymenu.append(it.get("z"))
        else:
            expected[short(it.get("z"))] += 1

got = Counter()
ext = []
for c in LAY["cats"]:
    for g in c["groups"]:
        for it in g["items"]:
            if it.get("ext"):
                ext.append(it["z"])
            else:
                got[it["z"]] += 1

missing = expected - got
extra = got - expected
print("official menu entries:", sum(expected.values()) + len(mymenu), "(My Menu:", len(mymenu), ")")
print("v7 rows from official menu:", sum(got.values()))
print("v7 EXT rows:", len(ext))
print("missing:", dict(missing) or "none")
print("duplicated/unexpected:", dict(extra) or "none")
print("My Menu actions removed on purpose:", "、".join(mymenu))
assert not missing and not extra, "coverage mismatch"

names = [(c["name"], len(c["groups"]), sum(len(g["items"]) for g in c["groups"])) for c in LAY["cats"] if c["groups"]]
print("categories:", ", ".join("%s %d组/%d项" % n for n in names))
