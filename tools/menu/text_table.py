#!/usr/bin/env python3
"""text_table.py: Japanese / English / Chinese names of every item of the v7 menu (ui_prototype/v7_layout.json), from the camera's own string tables.
Enum items: the setting label of tools/menu/settings_schema.json (en / zh / ja). Other items: the item name (or the part outside / inside its parentheses) is looked up in the
firmware's simplified-Chinese table; the record id then gives the Japanese and English text of the same id. Output ui_prototype/v7_text_table.json (list of rows)."""
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from link_labels import load_strings  # noqa: E402

APP = ROOT / "unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/share/app"
ZH, JA, EN = (load_strings(APP / n) for n in ("string_simplifiedchinese.uxc", "string_japanese.uxc", "string_english.uxc"))
def norm(t):
    return re.sub(r"[\s·・:：]", "", unicodedata.normalize("NFKC", t))


by_zh = {}
for i, t in ZH.items():
    by_zh.setdefault(norm(t), []).append(i)
SCHEMA = {s["key"]: s for s in json.loads((ROOT / "tools/menu/settings_schema.json").read_text(encoding="utf-8"))}
LAY = json.loads((ROOT / "ui_prototype/v7_layout.json").read_text(encoding="utf-8"))


def variants(z):
    out = [z]
    m = re.match(r"^(.*?)[（(](.*)[）)](.*)$", z)
    if m:
        out += [m.group(1), m.group(2)]
    if "：" in z or ":" in z:
        out.append(re.split(r"[：:]", z, maxsplit=1)[1])
    return [norm(v) for v in out if v.strip()]


rows = []
for ci, c in enumerate(LAY["cats"]):
    for gi, g in enumerate(c["groups"]):
        for ri, it in enumerate(g["items"]):
            z, key = it["z"], it.get("key")
            row = {"cat": ci + 1, "group": gi, "row": ri, "cat_name": c["name"], "group_name": g["name"], "name": z, "key": key, "ext": bool(it.get("ext")), "ja": "", "en": "", "zh_fw": "", "src": "", "id": 0, "desc_zh": "", "desc_ja": "", "desc_en": ""}
            if key and key in SCHEMA:
                lab = SCHEMA[key]["label"]
                row.update(ja=lab.get("ja", ""), en=lab.get("en", ""), zh_fw=lab.get("zh", ""), src="schema", id=SCHEMA[key].get("text_id", 0))
            elif not it.get("ext"):
                for v in variants(z):
                    ids = [i for i in by_zh.get(v, []) if i in JA and i in EN]
                    if ids:
                        i = ids[0]
                        row.update(ja=JA[i], en=EN[i], zh_fw=ZH[i], src="strings:%d" % len(ids), id=i)
                        break
            d = row["id"] + 1 if row["id"] else 0
            if d in ZH and d in JA and d in EN and ZH[d].endswith("。"):   # the camera's own one-sentence description sits right behind the label
                row.update(desc_zh=ZH[d], desc_ja=JA[d].replace("\n", ""), desc_en=EN[d].replace("\n", " "))
            rows.append(row)
(ROOT / "ui_prototype/v7_text_table.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
have = sum(1 for r in rows if r["ja"])
print("with a firmware description:", sum(1 for r in rows if r["desc_zh"]))
print("items", len(rows), "with Japanese", have, "| schema", sum(1 for r in rows if r["src"] == "schema"), "| strings", sum(1 for r in rows if r["src"].startswith("strings")), "| ext", sum(1 for r in rows if r["ext"]), "| missing", [r["name"] for r in rows if not r["ja"] and not r["ext"]][:40])
