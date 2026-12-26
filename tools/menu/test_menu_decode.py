import json, os, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
NODES = json.load(open(os.path.join(HERE, "nodes.json"), encoding="utf-8"))["nodes"]
ROOTS = json.load(open(os.path.join(HERE, "roots.json"), encoding="utf-8"))
REPORT = open(os.path.join(HERE, "nodes_report.txt"), encoding="utf-8").read()
BY_NAME = {n["name"]: n for n in NODES}

class T(unittest.TestCase):
    def test_counts(self):
        self.assertEqual(len(NODES), 15647)
        self.assertEqual(len(ROOTS), 456)
        self.assertEqual(sum(1 for r in ROOTS if r["kind"] == 2), 371)
        self.assertEqual(sum(1 for r in ROOTS if r["kind"] == 0), 85)
        with_par = sum(1 for n in NODES if n["parent"])
        self.assertTrue(7203 <= with_par <= 7403, f"with parent {with_par}")
        top = len(NODES) - with_par
        self.assertTrue(8244 <= top <= 8444, f"top-level {top}")

    def test_focusarea(self):
        r = BY_NAME["cmnViewSettingNodeRootFocusArea"]
        self.assertEqual(r["id"], 0x30); self.assertEqual(r["kind"], 2)
        self.assertEqual(len(r["children"]), 27)
        first = BY_NAME[r["children"][0]]
        self.assertEqual(first["name"], "cmnViewSettingNodeFocusAreaWide")
        self.assertEqual(first["id"], 1); self.assertEqual(first["w9"], 2)
        self.assertEqual(first["parent"], r["name"])
        self.assertEqual(len(r["props"]), 5); self.assertEqual(r["props"][0], [0, 0, 0x0204e054])
        self.assertEqual(len(first["props"]), 8)
        self.assertEqual(first["props"][0], [0, 0, 0x0204e055])
        self.assertEqual(first["props"][1], [1, 0, 0x0205d20b])

    def test_movieframerate_antiflicker(self):
        m = BY_NAME["cmnViewSettingNodeRootMovieFramerateHfr"]
        self.assertEqual(m["id"], 0x120); self.assertEqual(len(m["children"]), 6)
        fps = [c for c in m["children"] if "fps" in c]
        self.assertEqual(len(fps), 6)
        a = BY_NAME["cmnViewSettingNodeRootAntiFlickerShoot"]
        self.assertEqual(a["id"], 0x140); self.assertEqual(len(a["children"]), 2)
        shorts = [BY_NAME[c]["short"] for c in a["children"]]
        self.assertTrue(any("Off" in s for s in shorts) and any("On" in s for s in shorts), shorts)

    def test_parent_consistency(self):
        # verified on the camera dump: for the Root* settings every option points back to its setting (2069 links);
        # for other nodes (custom-key function lists) w4 is an outside owner pointer, so only roots are checked
        bad, links = [], 0
        for n in NODES:
            if not n["name"].startswith("cmnViewSettingNodeRoot"): continue
            for c in n["children"]:
                cp = BY_NAME.get(c)
                links += 1
                if cp is None or cp["parent"] != n["name"]: bad.append(f"{n['name']}->{c}")
        self.assertLessEqual(len(bad), 20, bad)   # 13 option nodes are shared between two settings (e.g. IntervalShootingOff)
        self.assertEqual(links, 2069)   # 371 first options + 1698 others

    def test_depth_and_report(self):
        depth = {}
        def d(p, seen=None):
            if p["name"] in depth: return depth[p["name"]]
            if seen is None: seen = set()
            if p["name"] in seen: return 1
            seen.add(p["name"])
            par = BY_NAME.get(p["parent"]) if p["parent"] else None
            depth[p["name"]] = (d(par, seen) + 1) if par else 1
            return depth[p["name"]]
        for n in NODES: d(n)
        self.assertLessEqual(max(depth.values()), 6)  # counts levels from 1 (6 levels = depth 5 below the top)
        lines = REPORT.strip().splitlines()
        self.assertLessEqual(len(lines), 3 + 20, f"violations in report: {lines[3:]}")

if __name__ == "__main__": unittest.main()
