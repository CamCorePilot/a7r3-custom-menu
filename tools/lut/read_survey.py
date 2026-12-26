"""Decode a LUT survey file pulled from the camera (/tmp/a7r_lut_survey.bin, written by the A7_LUT_PROBE build).

  .venv\\Scripts\\python.exe tools\\lut\\read_survey.py dumps\\s1\\SURVEY.bin [--json OUT.json]

Each record: "LSV1", tag (0 = start, 1+i = after style i, 0xfe = after restoring, 0x80+n = a later change), style value, FNV-1a hash, then the 1620-byte table.
Prints one line per record (non-zero points, value ranges, points that differ from the first record) and optionally writes the decoded grids."""
import argparse, json, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/a7r3-creative-look-lut/src"))
from sony_lut import camcore_lut as C  # noqa: E402

AVCAM = ROOT / "unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha3_unpacked/av-cam.bin"


def records(data):
    o = 0
    while o + 16 + C.LUT_BYTE_SIZE <= len(data):
        magic, tag, style, h = struct.unpack_from("<4sIII", data, o)
        if magic != b"LSV1":
            raise SystemExit("bad record magic at offset %d" % o)
        yield tag, style, h, data[o + 16:o + 16 + C.LUT_BYTE_SIZE]
        o += 16 + C.LUT_BYTE_SIZE


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--json")
    a = ap.parse_args()
    _, perm = C.extract_avcam_permutation(AVCAM.read_bytes())
    first, out = None, []
    for tag, style, h, payload in records(Path(a.file).read_bytes()):
        grid = C.decode_lut_405(payload, permutation=perm)
        nz = sum(1 for s in grid if any(s))
        diff = "-" if first is None else sum(1 for x, y in zip(grid, first) if x != y)
        rng = [(min(s[k] for s in grid), max(s[k] for s in grid)) for k in range(3)]
        print("tag %-4s style %-5s hash %08x  non-zero %3d  ranges Y%s Cb%s Cr%s  differs from first: %s" % (hex(tag), style if style < 0x7fffffff else -1, h, nz, rng[0], rng[1], rng[2], diff))
        first = first or grid
        out.append({"tag": tag, "style": style, "hash": h, "grid": grid})
    if a.json:
        Path(a.json).write_text(json.dumps(out))


main()
