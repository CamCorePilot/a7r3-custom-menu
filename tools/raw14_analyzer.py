"""Offline ARW analyzer: container / compression / black level / CFA code-value pattern.

Read-only. No network, no camera, no deployment. Unknown is reported as unknown.

Container facts (16-bit LE strip, tag values) are reported separately from
code-value facts (per-CFA-phase spacing, residues, offsets). Stored code values
describe only what is inside the file: a low-bit fraction, a tag, or a count of
distinct codes never proves ADC effective precision on its own, so whenever the
evidence combination is missing the result stays unknown.
"""
import argparse
import glob
import json
import os
import random
import struct
import sys

TIFF_TYPE_SIZE = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8, 11: 4, 12: 8}

TAG_WIDTH = 0x0100
TAG_HEIGHT = 0x0101
TAG_BITS = 0x0102
TAG_COMPRESSION = 0x0103
TAG_STRIP_OFFSETS = 0x0111
TAG_STRIP_BYTES = 0x0117
TAG_SUBIFD = 0x014A
TAG_WHITE_LEVEL = 0xC61D
BLACK_LEVEL_CANDIDATES = (0xC61E, 0xC61F, 0xC620, 0xC621, 0x0214)

PHASE_NAMES = ("x_even_y_even", "x_odd_y_even", "x_even_y_odd", "x_odd_y_odd")
MIN_PHASE_SAMPLES = 8
SATURATION_FRACTION_LIMIT = 0.5
CODE_UNKNOWN = "unknown"
CODE_CONSTANT = "constant"
CODE_SATURATED = "saturated"
CODE_SHIFTED16 = "12-bit-left-shifted-16"
CODE_STRIDE1_WIDE = "14-bit-range-stride-1"
CODE_STRIDED = "strided-comb"
MAX_14BIT_CODE = 16383
SPAN_13BIT_LIMIT = 8191


class UnknownFormat(Exception):
    pass


def read_tags(blob, off):
    n = struct.unpack_from("<H", blob, off)[0]
    out = {}
    for i in range(n):
        e = blob[off + 2 + i * 12: off + 14 + i * 12]
        if len(e) < 12:
            raise UnknownFormat("truncated IFD entry")
        tag, typ, cnt = struct.unpack_from("<HHI", e, 0)
        size = TIFF_TYPE_SIZE.get(typ, 1) * cnt
        if size <= 4:
            val = e[8:12]
        else:
            ptr = struct.unpack_from("<I", e[8:12],0)[0]
            val = blob[ptr: ptr + size]
        out[tag] = (typ, cnt, val)
    return out


def get_short(tags, tag):
    typ, cnt, val = tags[tag]
    if typ != 3 or cnt < 1:
        raise UnknownFormat("tag 0x%04x not SHORT" % tag)
    return struct.unpack_from("<H", val, 0)[0]


def get_long(tags, tag):
    typ, cnt, val = tags[tag]
    if typ != 4 or cnt < 1:
        raise UnknownFormat("tag 0x%04x not LONG" % tag)
    return struct.unpack_from("<I", val, 0)[0]


def parse_header(path):
    with open(path, "rb") as f:
        head = f.read(64)
    if len(head) < 8 or head[:4] != b"II\x2a\x00":
        raise UnknownFormat("not a little-endian TIFF/ARW")
    ifd0 = struct.unpack_from("<I", head, 4)[0]
    with open(path, "rb") as f:
        f.seek(ifd0)
        blob = f.read(1 << 20)
    t0 = read_tags(blob, 0)
    if TAG_SUBIFD not in t0:
        raise UnknownFormat("no SubIFD (private IFD) tag 0x014A")
    priv = get_long(t0, TAG_SUBIFD)
    f = open(path, "rb")
    f.seek(priv)
    blob = f.read(1 << 20)
    f.close()
    return read_tags(blob, 0)


def phase_index(x, y):
    return ((y & 1) << 1) | (x & 1)


def sample_pixels(path, tags, count, seed):
    width = get_short(tags, TAG_WIDTH)
    height = get_short(tags, TAG_HEIGHT)
    if width <= 0 or height <= 0:
        raise UnknownFormat("no pixels: width=%d height=%d" % (width, height))
    if count <= 0:
        raise UnknownFormat("sample count %d <= 0" % count)
    off = get_long(tags, TAG_STRIP_OFFSETS)
    nbytes = get_long(tags, TAG_STRIP_BYTES)
    if nbytes != width * height * 2:
        raise UnknownFormat(
            "strip %d B != W*H*2 (%d); container not 16-bit LE" % (nbytes, width * height * 2))
    rng = random.Random(seed)
    out = []
    with open(path, "rb") as f:
        for _ in range(count):
            x = rng.randrange(width)
            y = rng.randrange(height)
            f.seek(off + (y * width + x) * 2)
            out.append((x, y, struct.unpack("<H", f.read(2))[0]))
    return out


def _gcd(a, b):
    while b:
        a, b = b, a % b
    return a


def _residues(values, mod):
    return sorted(set(v % mod for v in values))


def phase_features(vals):
    if not vals:
        return {"count": 0, "min": None, "max": None, "stride": 0,
                "residues_mod4": [], "offset_mod4": None,
                "residues_mod16": [], "offset_mod16": None}
    uniq = sorted(set(vals))
    stride = 0
    for i in range(1, len(uniq)):
        stride = _gcd(stride, uniq[i] - uniq[i - 1])
    r4 = _residues(uniq, 4)
    r16 = _residues(uniq, 16)
    return {"count": len(vals), "min": min(vals), "max": max(vals), "stride": stride,
            "residues_mod4": r4, "offset_mod4": r4[0] if len(r4) == 1 else None,
            "residues_mod16": r16, "offset_mod16": r16[0] if len(r16) == 1 else None}


def saturation_fraction(vals, white):
    """Fraction of samples pinned on the top code, only when that top reaches white level."""
    if not vals:
        return 0.0
    top = max(vals)
    if white and top < white:
        return 0.0
    return sum(1 for v in vals if v == top) / float(len(vals))


def code_pattern(feats, sat_frac):
    if sum(f["count"] for f in feats) == 0:
        return CODE_UNKNOWN, ["no pixels sampled"]
    thin = [PHASE_NAMES[p] for p, f in enumerate(feats) if f["count"] < MIN_PHASE_SAMPLES]
    if thin:
        return CODE_UNKNOWN, ["fewer than %d samples in CFA phase(s): %s"
                              % (MIN_PHASE_SAMPLES, ", ".join(thin))]
    if sat_frac >= SATURATION_FRACTION_LIMIT:
        return CODE_SATURATED, ["%.1f%% of samples at or above the high level: saturated"
                                % (sat_frac * 100)]
    if all(f["stride"] == 0 for f in feats):
        return CODE_CONSTANT, ["every CFA phase holds one constant code value"]
    if all(f["residues_mod16"] == [0] for f in feats) and max(f["max"] for f in feats) >= 16:
        return CODE_SHIFTED16, []
    if all(f["stride"] == 1 for f in feats):
        top = max(f["max"] for f in feats)
        if top > MAX_14BIT_CODE:
            return CODE_UNKNOWN, ["code values above %d exceed the 14-bit range 0..%d (max=%d)"
                                  % (MAX_14BIT_CODE, MAX_14BIT_CODE, top)]
        # Each CFA phase's own span must exceed what 13 bits can hold;
        # judging by the absolute maximum alone or by mixed phases is not enough.
        if all(f["max"] - f["min"] > SPAN_13BIT_LIMIT for f in feats):
            return CODE_STRIDE1_WIDE, []
        return CODE_UNKNOWN, ["adjacent codes, but every CFA phase spans at most %d codes, "
                              "within the range 13 bits can hold"
                              % min(f["max"] - f["min"] for f in feats)]
    if any(f["stride"] > 1 for f in feats):
        return CODE_STRIDED, ["per-CFA-phase code spacing is %s, not adjacent codes: a comb "
                              "with fixed phase offsets shows no ADC precision"
                              % [f["stride"] for f in feats]]
    return CODE_UNKNOWN, ["code values give no spacing/residue evidence in any CFA phase"]


def analyze(path, sample=512, seed=1):
    rep = {"file": path, "status": "ok", "unknown_reasons": []}
    try:
        tags = parse_header(path)
        rep["width"] = get_short(tags, TAG_WIDTH)
        rep["height"] = get_short(tags, TAG_HEIGHT)
        bits_tag = get_short(tags, TAG_BITS)
        rep["bits_per_sample_tag"] = bits_tag
        comp = get_short(tags, TAG_COMPRESSION)
        rep["compression_tag"] = comp
        rep["compression"] = "uncompressed" if comp == 1 else "compressed-encoding-unknown"
        if comp != 1:
            rep["unknown_reasons"].append("compression=%d not decoded offline" % comp)
        white = get_short(tags, TAG_WHITE_LEVEL) if TAG_WHITE_LEVEL in tags else None
        rep["white_level_tag"] = white
        black = None
        for cand in BLACK_LEVEL_CANDIDATES:
            if cand in tags:
                typ, cnt, val = tags[cand]
                black = {"tag": "0x%04x" % cand, "type": typ, "count": cnt,
                         "semantics": "unconfirmed"}
                break
        rep["black_level_tag"] = black
        if black is None:
            rep["unknown_reasons"].append("no black-level tag in private IFD")
        nbytes = get_long(tags, TAG_STRIP_BYTES)
        expected = get_short(tags, TAG_WIDTH) * get_short(tags, TAG_HEIGHT) * 2
        if nbytes != expected:
            rep["container"] = "unknown"
            rep["unknown_reasons"].append(
                "strip %d B != W*H*2 (%d); container not 16-bit LE" % (nbytes, expected))
        else:
            rep["container"] = "16-bit little-endian"

        pixels = []
        if comp == 1 and rep["container"] == "16-bit little-endian":
            pixels = sample_pixels(path, tags, sample, seed)
        else:
            rep["unknown_reasons"].append("pixels not sampled: compressed or non-16-bit container")

        by_phase = [[] for _ in range(4)]
        for x, y, v in pixels:
            by_phase[phase_index(x, y)].append(v)
        feats = [phase_features(p) for p in by_phase]
        allv = [v for p in by_phase for v in p]
        sat = saturation_fraction(allv, white)
        pattern, reasons = code_pattern(feats, sat)
        rep["sample_count"] = len(allv)
        rep["phases"] = dict(zip(PHASE_NAMES, feats))
        rep["saturation_fraction"] = round(sat, 3)
        rep["code_value_pattern"] = pattern
        if allv:
            rep["sample_min"] = min(allv)
            rep["sample_max"] = max(allv)
            rep["frac_low2_nonzero"] = round(sum(1 for v in allv if v & 0x3) / float(len(allv)), 3)
            rep["frac_low4_nonzero"] = round(sum(1 for v in allv if v & 0xF) / float(len(allv)), 3)
        else:
            rep["sample_min"] = None
            rep["sample_max"] = None
            rep["frac_low2_nonzero"] = None
            rep["frac_low4_nonzero"] = None
        rep["unknown_reasons"].extend(reasons)
        if bits_tag not in (12, 14):
            rep["unknown_reasons"].append("bits_per_sample=%d not 12/14" % bits_tag)
        elif pattern == CODE_STRIDE1_WIDE and bits_tag != 14:
            rep["unknown_reasons"].append(
                "adjacent codes spanning beyond the 13-bit range in the data "
                "but bits_per_sample tag says %d" % bits_tag)
        elif pattern == CODE_SHIFTED16 and bits_tag != 12:
            rep["unknown_reasons"].append(
                "every code value is a multiple of 16 but bits_per_sample tag says %d" % bits_tag)
    except UnknownFormat as ex:
        rep["status"] = "unknown"
        rep["unknown_reasons"].append(str(ex))
    except (OSError, struct.error) as ex:
        rep["status"] = "unknown"
        rep["unknown_reasons"].append("read error: %s" % ex)
    return rep


def verdict(rep):
    if rep["status"] != "ok":
        return "unknown"
    if rep.get("compression") != "uncompressed":
        return "unknown"
    pattern = rep.get("code_value_pattern")
    tag = rep.get("bits_per_sample_tag")
    if pattern == CODE_SHIFTED16 and tag == 12:
        return "12bit-shifted-codes"
    if pattern == CODE_STRIDE1_WIDE and tag == 14:
        return "14bit-range-codes"
    return "unknown"


def discover(roots):
    files = []
    for root in roots:
        files.extend(sorted(glob.glob(os.path.join(root, "**", "*.ARW"), recursive=True)))
    return files


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="raw14_analyzer.py",
        description="Offline read-only ARW analyzer: container, compression, black level, "
                    "stored code-value pattern. Code values describe file contents only and "
                    "never claim ADC precision. Reports unknown when unsupported.")
    ap.add_argument("--files", nargs="*", default=None, help="ARW paths (default: auto-discover under dumps/, photos/, photos8/)")
    ap.add_argument("--sample", type=int, default=512, help="pixels sampled per file (default 512)")
    ap.add_argument("--seed", type=int, default=1, help="sampling seed")
    ap.add_argument("--limit", type=int, default=0, help="max files to analyze (0 = all)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)
    files = args.files if args.files else discover(["dumps", "photos", "photos8"])
    if args.limit:
        files = files[: args.limit]
    reps = []
    for p in files:
        reps.append(analyze(p, sample=args.sample, seed=args.seed))
    if args.json:
        print(json.dumps(reps, ensure_ascii=False, indent=1))
        return 0
    for rep in reps:
        v = verdict(rep)
        print("%s -> %s" % (rep["file"], v))
        if rep["status"] == "ok":
            print("  container=%s compression=%s bits_tag=%s white=%s black=%s pattern=%s min=%s max=%s low2f=%s low4f=%s sat=%s" % (
                rep["container"], rep["compression"], rep["bits_per_sample_tag"],
                rep["white_level_tag"], rep["black_level_tag"], rep["code_value_pattern"],
                rep["sample_min"], rep["sample_max"], rep["frac_low2_nonzero"],
                rep["frac_low4_nonzero"], rep["saturation_fraction"]))
            for name in PHASE_NAMES:
                p = rep["phases"][name]
                print("    %s n=%d min=%s max=%s stride=%s residues4=%s offset4=%s residues16=%s" % (
                    name, p["count"], p["min"], p["max"], p["stride"],
                    p["residues_mod4"], p["offset_mod4"], p["residues_mod16"]))
        for r in rep["unknown_reasons"]:
            print("  unknown: %s" % r)
    ok = sum(1 for r in reps if verdict(r) != "unknown")
    print("analyzed=%d resolved=%d unknown=%d" % (len(reps), ok, len(reps) - ok))
    return 0


if __name__ == "__main__":
    sys.exit(main())






