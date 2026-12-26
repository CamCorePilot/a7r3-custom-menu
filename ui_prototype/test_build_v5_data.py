import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_v5_data as b

def walk(o):
    if isinstance(o, dict):
        for v in o.values(): yield from walk(v)
    elif isinstance(o, list):
        for v in o: yield from walk(v)
    elif isinstance(o, str): yield o

class TestCleaner(unittest.TestCase):
    def test_glyphs_and_ws(self):
        self.assertEqual(b.clean("\uE001Frame   Rate\uF000"), "Frame Rate")
        self.assertEqual(b.clean(None), "")

class TestAmbiguity(unittest.TestCase):
    def test_movie_and_still(self):
        e = {"status": "ambiguous", "matches": ["MovieFileFormat", "StlImageRecordFormat"]}
        self.assertEqual(b.pick_match(e, "File Format (movie)"), "MovieFileFormat")
        self.assertEqual(b.pick_match(e, "Aspect Ratio (still image)"), "StlImageRecordFormat")
        self.assertEqual(b.pick_match({"status": "ambiguous", "matches": ["A", "B"]}, "Plain"), "A")

class TestData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b.build()
        cls.data = json.loads((Path(b.__file__).resolve().parent / "v5_data.json").read_text(encoding="utf-8"))

    def test_focusarea(self):
        self.assertIn("FocusArea", self.data["S"])
        self.assertEqual(len(self.data["S"]["FocusArea"]["o"]), 5)  # 22 of its 27 options are unlabeled internal variants
        self.assertEqual(self.data["S"]["FocusArea"]["i"], 0x30)

    def test_q(self):
        self.assertIn("DriveMode", self.data["Q"])
        self.assertEqual(self.data["Q"][0], "DriveMode")

    def test_no_glyphs(self):
        for s in walk(self.data):
            self.assertFalse(any(0xE000 <= ord(c) <= 0xF8FF for c in s), s)

    def test_links(self):
        self.assertGreaterEqual(len(self.data["L"]), 100)
        for k in self.data["L"].values(): self.assertIn(k, self.data["S"])

    def test_demo(self):
        for k, n in self.data["D"].items():
            self.assertIn(k, self.data["S"])
            ordinals = [o[0] for o in self.data["S"][k]["o"]]
            self.assertIn(n, ordinals)

    def test_size(self):
        p = Path(b.__file__).resolve().parent / "v5_data.json"
        self.assertLess(p.stat().st_size, 400 * 1024)

if __name__ == "__main__":
    unittest.main()
