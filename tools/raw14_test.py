"""Standalone automatic assertions for tools/raw14_analyzer.py. Run: python tools/raw14_test.py"""
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import raw14_analyzer as ra

FAILURES = []


def check(name, cond, detail=""):
    if cond:
        print("PASS %s" % name)
    else:
        FAILURES.append(name)
        print("FAIL %s %s" % (name, detail))


def make_arw(path, width, height, values, bits=14, comp=1, white=16383, strip_bytes=None):
    n_tags = 7
    ifd0_off = 8
    ifd0_size = 2 + n_tags0_entry(1) * 0 + 2 + 4
    priv_off = ifd0_off + 2 + 12 + 4
    data_off = priv_off + 2 + n_tags * 12 + 4
    out = bytearray()
    out += b"II\x2a\x00" + struct.pack("<I", ifd0_off)
    out += struct.pack("<H", 1)
    out += struct.pack("<HHII", 0x014A, 4, 1, priv_off)
    out += struct.pack("<I", 0)
    entries = [
        (0x0100, 3, 1, width),
        (0x0101, 3, 1, height),
        (0x0102, 3, 1, bits),
        (0x0103, 3, 1, comp),
        (0x0111, 4, 1, data_off),
        (0x0117, 4, 1, len(values) * 2 if strip_bytes is None else strip_bytes),
        (0xC61D, 3, 1, white),
    ]
    out += struct.pack("<H", len(entries))
    for tag, typ, cnt, val in entries:
        out += struct.pack("<HHI", tag, typ, cnt) + struct.pack("<I", val)
    out += struct.pack("<I", 0)
    assert len(out) == data_off, (len(out), data_off)
    out += struct.pack("<%dH" % len(values), *values)
    with open(path, "wb") as f:
        f.write(out)


def n_tags0_entry(x):
    return 0


def main():
    root = os.environ.get("RAW14_TEST_TMP")
    if root and os.name == "nt":
        # Python 3.13 mkdtemp uses a private ACL that excludes restricted tokens.
        import atexit, shutil, uuid
        tmp = os.path.join(root, "raw14test_" + uuid.uuid4().hex)
        os.mkdir(tmp)
        atexit.register(shutil.rmtree, tmp)
    else:
        tmp = tempfile.mkdtemp(prefix="raw14test_")
    help_rc = subprocess.call([sys.executable, os.path.join(HERE, "raw14_analyzer.py"), "--help"],
                              stdout=subprocess.DEVNULL)
    check("help-exit-0", help_rc == 0, "rc=%d" % help_rc)

    import random
    rng = random.Random(7)
    w = h = 64

    p14 = os.path.join(tmp, "synth14.ARW")
    vals14 = [rng.randrange(0, 16384) for _ in range(w * h)]
    make_arw(p14, w, h, vals14, bits=14)
    r = ra.analyze(p14, sample=512, seed=3)
    # 旧断言直接要求"14 位 ADC"结论;存储码值只能证明码值特征,不能证明 ADC 有效精度,
    # 故改为验证"四相均为相邻码值且跨越 4095 以上"这一码值特征 + 容器/标签一致性。
    check("14bit-codes-verdict", ra.verdict(r) == "14bit-range-codes", str(r))
    check("14bit-codes-pattern", r.get("code_value_pattern") == "14-bit-range-stride-1", str(r))
    check("14-bit-container", r.get("container") == "16-bit little-endian", str(r))
    check("14-bit-compression", r.get("compression") == "uncompressed", str(r))

    p12 = os.path.join(tmp, "synth12.ARW")
    vals12 = [(rng.randrange(0, 4096) << 4) for _ in range(w * h)]
    make_arw(p12, w, h, vals12, bits=12)
    r = ra.analyze(p12, sample=512, seed=3)
    check("12-shift-verdict", ra.verdict(r) == "12bit-shifted-codes", str(r))
    check("12-shift-pattern", r.get("code_value_pattern") == "12-bit-left-shifted-16", str(r))

    p_ramp = os.path.join(tmp, "synth_ramp4.ARW")
    vals_ramp = [4 * (y * w + x) + (((y & 1) << 1) | (x & 1)) for y in range(h) for x in range(w)]
    make_arw(p_ramp, w, h, vals_ramp, bits=14)
    r = ra.analyze(p_ramp, sample=512, seed=3)
    check("ramp4-not-14bit", ra.verdict(r) == "unknown", str(r))
    check("ramp4-pattern", r.get("code_value_pattern") == "strided-comb", str(r))
    # 随机稀疏采样只能看到真实间距的整数倍,故验证间距为 4 的倍数且大于 1(非相邻码值)。
    check("ramp4-stride-multiple-of-4",
          all(f["stride"] % 4 == 0 and f["stride"] > 1 for f in r.get("phases", {}).values()), str(r))
    check("ramp4-phase-offsets",
          sorted(f["offset_mod4"] for f in r.get("phases", {}).values()) == [0, 1, 2, 3], str(r))
    check("ramp4-four-phases", len(r.get("phases", {})) == 4, str(r))

    p_off = os.path.join(tmp, "synth_phase_offsets.ARW")
    per_phase = [0, 0, 0, 0]
    vals_off = []
    for y in range(h):
        for x in range(w):
            p = ((y & 1) << 1) | (x & 1)
            vals_off.append(5000 + p * 100 + per_phase[p])
            per_phase[p] += 1
    make_arw(p_off, w, h, vals_off, bits=14)
    r = ra.analyze(p_off, sample=512, seed=3)
    # 样本码值仅覆盖 5000..6323,每相跨度约 1024 个码,未超过 13 位可容纳范围;
    # 仅凭相邻间距无法排除 13 位码值,故期望改为 unknown,保留间距/偏移检查。
    check("phase-offset-verdict", ra.verdict(r) == "unknown", str(r))
    check("phase-offset-stride1",
          all(f["stride"] == 1 for f in r.get("phases", {}).values()), str(r))
    check("phase-offset-distinct-min",
          len(set(f["min"] for f in r.get("phases", {}).values())) == 4, str(r))

    # range13:random.Random(7) 均匀生成 64x64,闭区间 0..8191,标签 14 位。
    # 每相跨度不超过 13 位可容纳范围,不得给出 14 位范围特征。
    rng_r13 = random.Random(7)
    p_r13 = os.path.join(tmp, "synth_range13.ARW")
    vals_r13 = [rng_r13.randrange(0, 8192) for _ in range(w * h)]
    make_arw(p_r13, w, h, vals_r13, bits=14)
    r = ra.analyze(p_r13, sample=512, seed=3)
    check("range13-verdict", ra.verdict(r) == "unknown", str(r))
    check("range13-pattern", r.get("code_value_pattern") != "14-bit-range-stride-1", str(r))

    # biased12:random.Random(7) 均匀生成 64x64,闭区间 512..4607,标签 14 位。
    # 像 12 位码加偏移,每相跨度未超过 13 位可容纳范围,不得给出 14 位范围特征。
    rng_b12 = random.Random(7)
    p_b12 = os.path.join(tmp, "synth_biased12.ARW")
    vals_b12 = [rng_b12.randrange(512, 4608) for _ in range(w * h)]
    make_arw(p_b12, w, h, vals_b12, bits=14)
    r = ra.analyze(p_b12, sample=512, seed=3)
    check("biased12-verdict", ra.verdict(r) == "unknown", str(r))
    check("biased12-pattern", r.get("code_value_pattern") != "14-bit-range-stride-1", str(r))

    # overflow16:random.Random(7) 均匀生成 64x64,闭区间 0..65535,标签 14 位。
    # 码值越过 14 位范围(0..16383),不得给出 14 位范围特征。
    rng_o16 = random.Random(7)
    p_o16 = os.path.join(tmp, "synth_overflow16.ARW")
    vals_o16 = [rng_o16.randrange(0, 65536) for _ in range(w * h)]
    make_arw(p_o16, w, h, vals_o16, bits=14)
    r = ra.analyze(p_o16, sample=512, seed=3)
    check("overflow16-verdict", ra.verdict(r) == "unknown", str(r))
    check("overflow16-pattern", r.get("code_value_pattern") != "14-bit-range-stride-1", str(r))

    vals16 = [16 * i for i in range(w * h)]
    p16 = os.path.join(tmp, "synth16i.ARW")
    make_arw(p16, w, h, vals16, bits=12)
    r = ra.analyze(p16, sample=512, seed=3)
    check("16i-pattern", r.get("code_value_pattern") == "12-bit-left-shifted-16", str(r))
    check("16i-verdict", ra.verdict(r) == "12bit-shifted-codes", str(r))
    check("16i-not-14bit", ra.verdict(r) != "14bit-range-codes", str(r))

    p16b = os.path.join(tmp, "synth16i_tag14.ARW")
    make_arw(p16b, w, h, vals16, bits=14)
    r = ra.analyze(p16b, sample=512, seed=3)
    check("16i-tag14-unknown", ra.verdict(r) == "unknown", str(r))
    check("16i-tag14-reason", any("tag says" in x for x in r["unknown_reasons"]), str(r))

    p_const = os.path.join(tmp, "synth_const.ARW")
    make_arw(p_const, w, h, [1000] * (w * h), bits=14)
    r = ra.analyze(p_const, sample=512, seed=3)
    check("const-pattern", r.get("code_value_pattern") == "constant", str(r))
    check("const-unknown", ra.verdict(r) == "unknown", str(r))

    p_sat = os.path.join(tmp, "synth_saturated.ARW")
    vals_sat = [16383 if k % 5 < 3 else (k * 7) % 16383 for k in range(w * h)]
    make_arw(p_sat, w, h, vals_sat, bits=14)
    r = ra.analyze(p_sat, sample=512, seed=3)
    check("sat-pattern", r.get("code_value_pattern") == "saturated", str(r))
    check("sat-unknown", ra.verdict(r) == "unknown", str(r))
    check("sat-reason", any("saturat" in x for x in r["unknown_reasons"]), str(r))

    p_small = os.path.join(tmp, "synth_small.ARW")
    make_arw(p_small, w, h, vals14, bits=14)
    r = ra.analyze(p_small, sample=4, seed=3)
    check("small-unknown", ra.verdict(r) == "unknown", str(r))
    check("small-reason", any("CFA phase" in x for x in r["unknown_reasons"]), str(r))

    p_empty = os.path.join(tmp, "synth_empty.ARW")
    make_arw(p_empty, 0, 0, [], bits=14)
    r = ra.analyze(p_empty)
    check("empty-unknown", ra.verdict(r) == "unknown", str(r))
    check("empty-reason", any("no pixels" in x for x in r["unknown_reasons"]), str(r))

    p_bad = os.path.join(tmp, "synth_stripbad.ARW")
    make_arw(p_bad, w, h, vals14, bits=14, strip_bytes=len(vals14) * 2 - 2)
    r = ra.analyze(p_bad, sample=512, seed=3)
    check("stripbad-container", r.get("container") == "unknown", str(r))
    check("stripbad-no-sample", r.get("sample_count") == 0, str(r))
    check("stripbad-unknown", ra.verdict(r) == "unknown", str(r))

    pc = os.path.join(tmp, "synthcomp.ARW")
    make_arw(pc, w, h, vals14, bits=14, comp=2)
    r = ra.analyze(pc, sample=64, seed=3)
    check("compressed-unknown", ra.verdict(r) == "unknown", str(r))
    check("compressed-reason", any("compression" in x for x in r["unknown_reasons"]), str(r))
    check("compressed-no-sample", r.get("sample_count") == 0, str(r))

    pg = os.path.join(tmp, "garbage.ARW")
    with open(pg, "wb") as f:
        f.write(b"NOT A TIFF FILE" * 10)
    r = ra.analyze(pg)
    check("garbage-unknown", r["status"] == "unknown" and ra.verdict(r) == "unknown", str(r))

    pm = os.path.join(tmp, "mismatch.ARW")
    make_arw(pm, w, h, vals14, bits=12)
    r = ra.analyze(pm, sample=256, seed=3)
    check("mismatch-unknown", ra.verdict(r) == "unknown", str(r))
    check("mismatch-reason", any("tag says" in x for x in r["unknown_reasons"]), str(r))

    print("failures=%d" % len(FAILURES))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
