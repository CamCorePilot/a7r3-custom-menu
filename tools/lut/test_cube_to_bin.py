"""Host tests for the .cube importer: python tools/lut/test_cube_to_bin.py"""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cube_to_bin import Cube, build_table, apply_table  # noqa: E402
from sony_lut.camcore_lut import decode_lut_405, build_parity_permutation  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src" / "a7r3-creative-look-lut" / "src"))


def cube_text(n, fn, domain=None):
    lines = [f"LUT_3D_SIZE {n}"]
    if domain:
        lines += [f"DOMAIN_MIN {' '.join(str(v) for v in domain[0])}",
                  f"DOMAIN_MAX {' '.join(str(v) for v in domain[1])}"]
    for b in range(n):
        for g in range(n):
            for r in range(n):
                ro, go, bo = fn(r / (n - 1), g / (n - 1), b / (n - 1))
                lines.append(f"{ro:.6f} {go:.6f} {bo:.6f}")
    return "\n".join(lines) + "\n"


class T(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory()
        self.dir = Path(self.td.name)

    def tearDown(self):
        self.td.cleanup()

    def write(self, text):
        p = self.dir / "t.cube"
        p.write_text(text)
        return Cube(p)

    def test_identity_is_zero_table(self):
        c = self.write(cube_text(17, lambda r, g, b: (r, g, b)))
        words, rep = build_table(c)
        self.assertEqual(words, [0] * 405)
        self.assertEqual(rep["clipped"], 0)

    def test_red_push_gives_positive_cr(self):
        c = self.write(cube_text(17, lambda r, g, b: (min(1.0, r * 1.15), g, b)))
        words, _ = build_table(c)
        s = decode_lut_405(struct.pack("<405I", *words))
        at = lambda y, cb, cr: s[y * 81 + cb * 9 + cr]  # noqa: E731
        self.assertGreater(at(2, 4, 6)[2], 0)     # Y=128, Cb=0, Cr=+64 (in gamut)
        self.assertEqual(at(2, 4, 8)[2], 0)       # saturated corner: already at max red, nothing to push
        self.assertLessEqual(at(2, 4, 0)[2], 0)    # no red to push at the blue end

    def test_blue_push_gives_positive_cb(self):
        c = self.write(cube_text(17, lambda r, g, b: (r, g, min(1.0, b * 1.15))))
        words, _ = build_table(c)
        s = decode_lut_405(struct.pack("<405I", *words))
        self.assertGreater(s[2 * 81 + 6 * 9 + 4][1], 0)

    def test_extreme_look_reports_clipping(self):
        c = self.write(cube_text(17, lambda r, g, b: (min(1.0, r * 2.0), g, b)))
        _, rep = build_table(c)
        self.assertGreater(rep["clipped"], 0)

    def test_scale_tames_clipping(self):
        c = self.write(cube_text(17, lambda r, g, b: (min(1.0, r * 2.0), g, b)))
        _, full = build_table(c)
        _, half = build_table(c, 0.4)
        self.assertLess(half["clipped"], full["clipped"])

    def test_domain_is_honoured(self):
        fn = lambda r, g, b: (b, g, r)  # noqa: E731  swap R/B
        plain = self.write(cube_text(17, fn))
        dom = self.write(cube_text(17, fn, ((-0.5, -0.5, -0.5), (1.5, 1.5, 1.5))))
        w1, _ = build_table(plain)
        w2, _ = build_table(dom)
        self.assertNotEqual(w1, w2)

    def test_bad_point_count_rejected(self):
        p = self.dir / "bad.cube"
        p.write_text("LUT_3D_SIZE 17\n0 0 0\n")
        with self.assertRaises(SystemExit):
            Cube(p)

    def test_no_luma_zeroes_y(self):
        c = self.write(cube_text(17, lambda r, g, b: (min(1.0, r * 1.1), g, b)))
        words, _ = build_table(c, luma=False)
        s = decode_lut_405(struct.pack("<405I", *words))
        self.assertTrue(all(x[0] == 0 for x in s))
        self.assertGreater(s[2 * 81 + 4 * 9 + 6][2], 0)   # chroma look kept

    def test_apply_matches_grid_at_points(self):
        c = self.write(cube_text(17, lambda r, g, b: (min(1.0, r * 1.1), g, b)))
        words, _ = build_table(c)
        s = decode_lut_405(struct.pack("<405I", *words))
        y, cb, cr = 128, 0, 64
        out = apply_table(s, y, cb, cr)
        self.assertGreater(out[0], y)                       # pushing red also lifts luma (Y weights R)
        self.assertGreater(out[2], cr)

    def test_input_range_and_cineon_premap(self):
        lines = ["LUT_3D_SIZE 5", "LUT_3D_INPUT_RANGE 0.0 1.0"]
        for b in range(5):
            for g in range(5):
                for r in range(5):
                    lines.append(f"{r / 4:.6f} {g / 4:.6f} {b / 4:.6f}")
        c = self.write("\n".join(lines) + "\n")
        words, rep = build_table(c, luma=False, cineon=True)
        self.assertEqual(len(words), 405)
        s = decode_lut_405(struct.pack("<405I", *words))
        self.assertTrue(all(x[0] == 0 for x in s))


if __name__ == "__main__":
    unittest.main(verbosity=2)
