"""Offline checks for the v6 layout + generated page (no browser, no camera)."""
import json
import unittest
from pathlib import Path

import build_v6_layout as layout
import build_v6  # noqa: F401  (builds a7r3_menu_prototype_v6.html on import)

HERE = Path(__file__).resolve().parent


class TestV6(unittest.TestCase):
    def test_categories_and_items(self):
        L = json.loads((HERE / "v6_layout.json").read_text(encoding="utf-8"))
        names = [c["name"] for c in L["cats"]]
        self.assertEqual(names, ["拍摄", "对焦", "连接", "播放", "系统", "我的菜单", "快捷设置", "原厂菜单"])
        items = [i for c in L["cats"] for g in c["groups"] for i in g["items"]]
        self.assertEqual(len(items), 201)  # 206 official items minus the 5 My Menu management actions
        data = json.loads((HERE / "v5_data.json").read_text(encoding="utf-8"))
        for it in items:
            if it["key"]:
                self.assertIn(it["key"], data["S"], it["z"])

    def test_groups_are_small(self):
        L = json.loads((HERE / "v6_layout.json").read_text(encoding="utf-8"))
        for c in L["cats"]:
            self.assertLessEqual(len(c["groups"]), 7, c["name"])  # middle column shows 7 rows without scrolling

    def test_html_has_no_placeholders(self):
        h = (HERE / "a7r3_menu_prototype_v6.html").read_text(encoding="utf-8")
        for token in ("__DATA__", "__LAYOUT__", "__QUICK__", "__MY__", "__EXTRA__"):
            self.assertNotIn(token, h)
        self.assertIn('id="dev"', h)


if __name__ == "__main__":
    unittest.main()
