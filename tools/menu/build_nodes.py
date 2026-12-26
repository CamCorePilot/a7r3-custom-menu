import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dec_lib

BASE = dec_lib.BASE
violations = []

def short_name(n):
    s = n[len("cmnViewSettingNode"):] if n.startswith("cmnViewSettingNode") else n
    if n.startswith("cmnViewSettingNodeRoot") and s.startswith("Root"):
        s = s[4:]
    return s

def read_props(w3, name):
    if w3 == 0:
        return None
    lib = dec_lib.rel(w3)
    if lib is None or not dec_lib.in_bss(lib):
        violations.append(f"{name}: holder pointer does not resolve (w3={w3:#x})")
        return None
    try:
        list_ptr = dec_lib.live_word(lib)
        count = dec_lib.live_word(lib + 4)
    except Exception as e:
        violations.append(f"{name}: holder read failed ({e})")
        return None
    if count == 0:
        return None
    lp = dec_lib.rel(list_ptr)
    if lp is None:
        violations.append(f"{name}: property list not found (w3={w3:#x}, count={count})")
        return None
    props = []
    for i in range(count):
        va = lp + 12 * i
        pid = dec_lib.static_word(va); flag = dec_lib.static_word(va + 4); val = dec_lib.static_word(va + 8)
        if pid is None or flag is None or val is None:
            violations.append(f"{name}: property list not found (entry {i} unreadable, count={count})")
            return None
        props.append([pid, flag, val])
    return props

def read_children(w1, w2, name):
    if w2 == 0:
        return []
    lib = dec_lib.rel(w1)
    if lib is None:
        violations.append(f"{name}: child array pointer does not resolve (w1={w1:#x}, w2={w2})")
        return ["?"] * w2
    out = []
    bad_idx = []
    for i in range(w2):
        va = dec_lib.static_word(lib + 4 * i)
        if va is None or va not in dec_lib.node_by_va:
            bad_idx.append(i); out.append("?")
        else:
            out.append(dec_lib.node_by_va[va])
    if bad_idx:
        violations.append(f"{name}: child count mismatch expected {w2} resolved {w2 - len(bad_idx)} (unresolved at index {bad_idx})")
    return out

parsed = []
for va, size, name, shndx in dec_lib.objs:
    w = dec_lib.node_words(va)
    children = read_children(w[1], w[2], name)
    props = read_props(w[3], name)
    if w[4] < BASE:
        parent, parent_ext = None, f"{w[4]:#x}"
    else:
        lib = dec_lib.rel(w[4])
        if lib is not None and lib in dec_lib.node_by_va:
            parent, parent_ext = dec_lib.node_by_va[lib], None
        else:
            violations.append(f"{name}: parent pointer does not resolve (w4={w[4]:#x})")
            parent, parent_ext = None, None
    parsed.append({"va": va, "name": name, "short": short_name(name), "id": w[7], "kind": w[5],
                   "w6": w[6], "w9": w[9], "parent": parent, "parent_ext": parent_ext,
                   "children": children, "props": props})

by_name = {p["name"]: p for p in parsed}
for n in parsed:
    for c in n["children"]:
        if c == "?":
            continue
        cp = by_name.get(c)
        if cp is None:
            violations.append(f"{n['name']}: child {c} not in node set")
            continue
        # w4 is the owner only for Root* settings; custom-key function lists point to an outside owner, so only roots are checked
        if n["name"].startswith("cmnViewSettingNodeRoot") and cp["parent"] != n["name"]:
            violations.append(f"{n['name']} lists {c} but its parent is {cp['parent']!r}")

# depth (cycle-safe)
depth = {}
def d(p, seen=None):
    if p["name"] in depth: return depth[p["name"]]
    if seen is None: seen = set()
    if p["name"] in seen: return 1
    seen.add(p["name"])
    par = by_name.get(p["parent"]) if p["parent"] else None
    depth[p["name"]] = (d(par, seen) + 1) if par else 1
    return depth[p["name"]]
for p in parsed: d(p)
max_depth = max(depth.values()) if depth else 0

n_roots = sum(1 for p in parsed if p["name"].startswith("cmnViewSettingNodeRoot"))
n_opts = sum(1 for p in parsed if p["kind"] == 2 and p["name"].startswith("cmnViewSettingNodeRoot"))
top = sum(1 for p in parsed if p["parent"] is None)
with_par = len(parsed) - top

nodes_json = {"base": f"{BASE:#x}", "nodes": [{k: v for k, v in p.items() if k != "va"} | {"va": hex(p["va"])} for p in parsed]}
roots = []
for p in parsed:
    if not p["name"].startswith("cmnViewSettingNodeRoot"): continue
    opts = []
    for c in p["children"]:
        cp = by_name.get(c)
        if cp is None:
            opts.append({"name": "?", "label": "?", "n": None, "props": None}); continue
        cs = cp["short"]
        label = cs[len(p["short"]):] if cs.startswith(p["short"]) else cs
        opts.append({"name": c, "label": label, "n": cp["id"], "props": cp["props"]})
    roots.append({"name": p["name"], "short": p["short"], "id": p["id"], "kind": p["kind"],
                  "n_options": len(opts), "options": opts, "props": p["props"]})

out = os.path.join(HERE, "nodes.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(nodes_json, f, ensure_ascii=False, indent=None)
with open(os.path.join(HERE, "roots.json"), "w", encoding="utf-8") as f:
    json.dump(roots, f, ensure_ascii=False, indent=None)
lines = [f"nodes: {len(parsed)}", f"roots: {n_roots} (options w5==2: {n_opts}, leaves w5==0: {n_roots - n_opts})",
         f"with parent: {with_par}  top-level: {top}  max depth: {max_depth}"]
lines += violations[:200]
with open(os.path.join(HERE, "nodes_report.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print(f"wrote {out}; roots={n_roots} violations={len(violations)}")
