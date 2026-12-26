"""Offline checks for v7: EXT features are inside the category tree and the shell has no home page."""
import json
import unittest
from pathlib import Path

import build_v7_layout as L
import build_v7  # noqa: F401  (builds a7r3_menu_prototype_v7.html on import)

HERE = Path(__file__).resolve().parent


class TestV7(unittest.TestCase):
    def test_ext_inserted(self):
        lay = json.loads((HERE / "v7_layout.json").read_text(encoding="utf-8"))
        keys = [i["key"] for c in lay["cats"] for g in c["groups"] for i in g["items"] if i.get("ext")]
        self.assertEqual(sorted(keys), sorted(L.ext_by_key))
        self.assertEqual(len(keys), 10)
        items = [i for c in lay["cats"] for g in c["groups"] for i in g["items"]]
        self.assertEqual(len(items), 211)

    def test_ext_counts(self):
        lay = json.loads((HERE / "v7_layout.json").read_text(encoding="utf-8"))
        n = {c["name"]: sum(len(g["items"]) for g in c["groups"]) for c in lay["cats"]}
        self.assertEqual(n["拍摄"], 98)
        self.assertEqual(n["连接"], 24)
        self.assertEqual(n["播放"], 22)
        self.assertEqual(n["系统"], 35)

    def test_html(self):
        h = (HERE / "a7r3_menu_prototype_v7.html").read_text(encoding="utf-8")
        for token in ("__DATA__", "__LAYOUT__", "__EXT__", "__QUICK__", "__CANDS__", "__RAIL__"):
            self.assertNotIn(token, h)
        self.assertIn("快捷设置", h)
        self.assertIn("v6.html", h)
        self.assertNotIn("我的菜单", h)  # removed: the 12-grid quick page is the only shortcut list
        lay = json.loads((HERE / "v7_layout.json").read_text(encoding="utf-8"))
        self.assertEqual([c["name"] for c in lay["cats"]], ["拍摄", "对焦", "连接", "播放", "系统", "快捷设置", "原厂菜单"])


if __name__ == "__main__":
    unittest.main()
