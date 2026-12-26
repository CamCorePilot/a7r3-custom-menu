#!/usr/bin/env python3
"""Attach human-readable names to decoded Sony A7R III settings tree and link camera menu items to it."""
import json, re
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent
LANGS = {"en": "english", "zh": "simplifiedchinese", "ja": "japanese"}  # ASSUMPTION: file stems match language names
STRING_DIR = Path(r"C:\Claude document\a7r3_fw_v310\unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\share\app")
PREFIXES = ("RecallShootSet", "CustomFunction", "Custom", "MemoryRecall")

def find(candidates):
    for c in candidates:
        p = Path(c)
        if p.is_file(): return p
    return None

ROOTS = find([SCRIPT/"roots.json", SCRIPT/"tools"/"menu"/"roots.json", SCRIPT/".."/"tools"/"menu"/"roots.json"])
CATALOG = find([SCRIPT/"ui_prototype"/"catalog"/"menu_catalog.json",
                SCRIPT/".."/"ui_prototype"/"catalog"/"menu_catalog.json",
                SCRIPT/".."/".."/"ui_prototype"/"catalog"/"menu_catalog.json"])

def load_strings(path):
    d = path.read_bytes(); recs = {}; i = 0; n = len(d) - 8
    while i < n:
        if d[i+3] == 0x1e:
            idv = int.from_bytes(d[i:i+4], "little"); j = i + 4; e = d.find(b"\0", j)
            if 0 < e - j < 400:
                try:
                    s = d[j:e].decode("utf-8")
                    if s and all(ch >= " " or ch in "\n\t" for ch in s):
                        recs[idv] = s; i = (e + 4) & ~3; continue
                except UnicodeDecodeError: pass
        i += 4
    return recs

def text_id(props):
    if not props: return None
    for p in props:
        if len(p) >= 3 and p[0] == 0 and p[1] == 0 and (p[2] >> 24) == 2:
            return (p[2] & 0xffffff) | 0x1e000000
    return None

def normalize(s):
    return re.sub(r"[^a-z0-9]+", "", s.lower())

def variant_a(name):
    return normalize(re.sub(r"\s*\([^()]*\)", "", name))

def variant_b(name):
    return normalize(re.sub(r"\s*\((?:still image|movie|still)\)\s*$", "", name, flags=re.I))

def variant_c(name):
    if ": " not in name: return None
    return normalize(name.rsplit(": ", 1)[1])

def variant_d(name):
    m = re.findall(r"\(([^()]*)\)", name)
    if not m: return None
    return normalize(m[-1])

def disambiguate(keys, norm_variant):
    kept = [k for k in keys if normalize(k) == norm_variant]
    if kept: return sorted(kept, key=len)
    rest = [k for k in keys if not any(k.startswith(p) for p in PREFIXES)]
    if rest: return sorted(rest, key=len)
    return sorted(keys, key=len)

def main():
    missing = []
    strings = {}
    for lang, stem in LANGS.items():
        p = STRING_DIR / f"string_{stem}.uxc"
        if not p.is_file(): missing.append(str(p)); continue
        strings[lang] = load_strings(p)

    roots = []
    if ROOTS is None: missing.append("roots.json (tools/menu next to script)")
    else: roots = json.loads(ROOTS.read_text(encoding="utf-8"))

    schema = []
    for r in roots:
        tid = text_id(r.get("props"))
        label = {lang: (strings[lang].get(tid) if lang in strings and tid is not None else None) for lang in LANGS}
        opts = []
        for o in r.get("options", []) or []:
            otid = text_id(o.get("props"))
            olab = {lang: (strings[lang].get(otid) if lang in strings and otid is not None else None) for lang in LANGS}
            opts.append({"n": o.get("n"), "key": o.get("label"), "text_id": otid, "label": olab})
        schema.append({"key": r.get("short"), "symbol": r.get("name"), "id": r.get("id"), "kind": r.get("kind"),
                       "text_id": tid, "label": label, "options": opts})

    index = {}
    for s in schema:
        en = (s["label"] or {}).get("en")
        if en: index.setdefault(normalize(en), []).append(s["key"])

    catalog_items = []
    if CATALOG is None: missing.append("menu_catalog.json (ui_prototype/catalog next to script)")
    else: catalog_items = json.loads(CATALOG.read_text(encoding="utf-8")).get("items", [])

    links = []
    for i, item in enumerate(catalog_items):
        en = item.get("en") or ""
        variant = None; matches = []; status = "none"
        for vname, fn in (("a", variant_a), ("b", variant_b), ("c", variant_c), ("d", variant_d)):
            norm = fn(en)
            if not norm: continue
            keys = index.get(norm, [])
            if not keys: continue
            matches = disambiguate(keys, norm)
            variant = vname; status = "exact" if len(matches) == 1 else "ambiguous"
            break
        links.append({"index": i, "path": item.get("path"), "en": en, "zh": item.get("zh"),
                      "variant": variant, "status": status, "matches": matches})

    (SCRIPT/"settings_schema.json").write_text(json.dumps(schema, ensure_ascii=False, indent=2), encoding="utf-8")
    (SCRIPT/"menu_links.json").write_text(json.dumps(links, ensure_ascii=False, indent=2), encoding="utf-8")

    counts = {s: sum(1 for l in links if l["status"] == s) for s in ("exact", "ambiguous", "none")}
    lines = ["# Menu links", f"exact: {counts['exact']} | ambiguous: {counts['ambiguous']} | none: {counts['none']}", "",
             "## Ambiguous / none", "| index | en | matches |", "|---|---|---|"]
    for l in links:
        if l["status"] != "exact": lines.append(f"| {l['index']} | {l['en']} | {', '.join(l['matches']) or '-'} |")
    lines += ["", "## Sample exact (first 40)", "| index | en | key |", "|---|---|---|"]
    shown = 0
    for l in links:
        if l["status"] == "exact" and shown < 40:
            lines.append(f"| {l['index']} | {l['en']} | {l['matches'][0] if l['matches'] else '-'} |"); shown += 1
    (SCRIPT/"menu_links.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    n_opts = sum(len(s["options"]) for s in schema)
    per_lang = {lang: (sum(1 for s in schema if (s["label"] or {}).get(lang)),
                       sum(1 for s in schema for o in s["options"] if (o["label"] or {}).get(lang))) for lang in LANGS}
    no_en = [s["key"] for s in schema if not (s["label"] or {}).get("en")]
    report = [f"settings with label: en={per_lang['en'][0]} zh={per_lang['zh'][0]} ja={per_lang['ja'][0]} (of {len(schema)})",
              f"options with label: en={per_lang['en'][1]} zh={per_lang['zh'][1]} ja={per_lang['ja'][1]} (of {n_opts})",
              "settings without English label: " + (", ".join(no_en) if no_en else "none")]
    if missing: report += ["missing data: " + "; ".join(missing)]
    (SCRIPT/"labels_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    if missing: print("MISSING DATA: " + "; ".join(missing))

if __name__ == "__main__": main()
