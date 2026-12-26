#!/usr/bin/env python3
import json, re, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import link_labels as ll

OUT = Path(__file__).resolve().parent

class TestNormalizerVariants(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(ll.normalize("Focus Area"), "focusarea")
        self.assertEqual(ll.normalize("Anti-flicker Shoot."), "antiflickershoot")
    def test_variants(self):
        self.assertEqual(ll.variant_a("File Format (still image)"), "fileformat")
        self.assertEqual(ll.variant_b("Movie Framerate (movie)"), "movieframerate")
        self.assertEqual(ll.variant_c("HDMI Settings: HDMI Resolution"), "hdmiresolution")
        self.assertIsNone(ll.variant_c("No colon here"))
        self.assertEqual(ll.variant_d("Protecting images (Protect)"), "protect")
        self.assertIsNone(ll.variant_d("No parens"))

class TestOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = json.loads((OUT/"settings_schema.json").read_text(encoding="utf-8"))
        cls.links = json.loads((OUT/"menu_links.json").read_text(encoding="utf-8"))
        cls.by_key = {s["key"]: s for s in cls.schema}
    def test_counts(self):
        self.assertEqual(len(self.schema), 456)
        self.assertEqual(len(self.links), 207)
    def test_every_setting_has_en(self):
        missing = [s["key"] for s in self.schema if not (s["label"] or {}).get("en")]
        self.assertEqual(missing, [])
    def test_focusarea(self):
        s = self.by_key["FocusArea"]
        self.assertEqual(s["id"], 0x30)
        self.assertEqual(s["label"]["en"], "Focus Area")
        self.assertEqual(s["label"]["zh"], "对焦区域")
        self.assertEqual(s["options"][0]["label"]["en"], "Wide")
    def test_antiflickershoot(self):
        s = self.by_key["AntiFlickerShoot"]
        self.assertEqual(re.sub(r"[-]", "", s["label"]["en"]), "Anti-flicker Shoot.")  # labels may carry private-use icon glyphs
        self.assertEqual(len(s["options"]), 2)
    def test_focusarea_link(self):
        item = next(l for l in self.links if l["en"] == "Focus Area")
        self.assertEqual(item["matches"][0], "FocusArea")
    def test_drivemode_link(self):
        item = next(l for l in self.links if l["en"] == "Drive Mode")
        self.assertEqual(item["matches"][0], "DriveMode")
    def test_exact_count(self):
        self.assertGreaterEqual(sum(1 for l in self.links if l["status"] == "exact"), 150)
    def test_match_keys_exist(self):
        keys = set(self.by_key)
        bad = [k for l in self.links for k in l["matches"] if k not in keys]
        self.assertEqual(bad, [])

if __name__ == "__main__": unittest.main()
