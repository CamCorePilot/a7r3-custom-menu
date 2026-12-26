import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ABBR = {"intvl": "interval", "comp": "compensation", "func": "function", "set": "setting",
        "sett": "setting", "reg": "registration", "disp": "display", "cont": "continuous",
        "shoot": "shooting", "sens": "sensitivity", "adj": "adjustment", "illum": "illuminator",
        "dist": "distance", "exp": "exposure", "rec": "record", "std": "standard",
        "num": "number", "auto": "auto"}
STOP = {"still", "image", "movie"}

def strip_paren(s): return re.sub(r'\s*\([^)]*\)\s*$', '', s).strip()
def norm(s): return re.sub(r'[^a-z0-9]', '', s.lower())
def tokens(s, drop_stop=True):
    s = re.sub(r'(?<=[a-z0-9])(?=[A-Z])', ' ', s)
    s = re.sub(r'(?<=[A-Za-z])(?=[0-9])|(?<=[0-9])(?=[A-Za-z])', ' ', s)
    out = []
    for t in re.findall(r'[a-z0-9]+', s.lower()):
        if drop_stop and t in STOP: continue
        out.append(ABBR.get(t, t))
    return out
def jaccard(a, b):
    sa, sb = set(a), set(b)
    if not sa or not sb: return 0.0
    j = len(sa & sb) / len(sa | sb)
    if a == b[:len(a)] or b == a[:len(b)]: j += 0.15
    return j

def main():
    args = sys.argv[1:]
    catalog_path = None
    if "--catalog" in args:
        i = args.index("--catalog"); catalog_path = args[i + 1]
    else:
        for cand in (os.path.join(HERE, "..", "..", "ui_prototype", "catalog", "menu_catalog.json"),):
            if os.path.exists(cand): catalog_path = cand; break
        if not catalog_path: raise SystemExit("no catalog found (use --catalog)")
    roots = json.load(open(os.path.join(HERE, "roots.json"), encoding="utf-8"))
    cat = json.load(open(catalog_path, encoding="utf-8"))["items"]
    root_tokens = [tokens(r["short"]) for r in roots]
    out = []
    for i, item in enumerate(cat):
        name = strip_paren(item["en"])
        exact = None
        nname = norm(name)
        for r in roots:
            if norm(r["short"]) == nname: exact = r["short"]; break
        itok = tokens(name)
        scored = []
        for j, r in enumerate(roots):
            s = jaccard(itok, root_tokens[j])
            if exact and norm(r["short"]) == nname: s = max(s, 1.0)
            scored.append((s, r))
        scored.sort(key=lambda x: -x[0])
        cands = [{"root": r["short"], "id": r["id"], "n_options": r["n_options"],
                  "first_options": [o["label"] for o in r["options"][:5]], "score": round(s, 4)}
                 for s, r in scored if s > 0][:6]
        out.append({"index": i, "path": item["path"], "en": item["en"], "zh": item["zh"],
                    "exact": exact, "candidates": cands})
    with open(os.path.join(HERE, "menu_match.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=None)
    n_exact = sum(1 for o in out if o["exact"])
    best = [o["candidates"][0]["score"] if o["candidates"] else None for o in out]
    hi = sum(1 for s in best if s is not None and s >= 0.6)
    lo = sum(1 for s in best if s is not None and s < 0.6)
    no = sum(1 for s in best if s is None)
    lines = ["| # | en | best candidate | score |", "|---|----|---------------|-------|"]
    for o in out:
        b = o["candidates"][0] if o["candidates"] else None
        lines.append(f"| {o['index']} | {o['en']} | {b['root'] if b else '-'} | {b['score'] if b else '-'} |")
    lines += ["", f"exact: {n_exact}  score>=0.6: {hi}  score<0.6: {lo}  no candidate: {no}"]
    with open(os.path.join(HERE, "menu_match.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print(f"items={len(out)} exact={n_exact} hi={hi} lo={lo} no={no}")

if __name__ == "__main__": main()
