"""PC-side importer: .cube (RGB 3D LUT) -> the camera's 1620-byte CamCore table (hardware slot order).

  python tools/lut/cube_to_bin.py LOOK.cube [-o a7r_lut.bin] [--preview out.png] [--scale 0.8]

The CamCore LUT works in Y/Cb/Cr with 5x9x9 points and signed-7-bit deltas, so each grid point is
converted to RGB, sampled through the cube (trilinear), converted back, and stored as out-in.
The menu's 自定义 option loads it; --push uploads it over USB to /tmp/a7r_lut.bin on the camera.
Clipping is reported, not hidden: the hardware only has 405 points and +-63 of delta per axis.
Luma deltas are dropped by default: restoring the table mid-frame tears as grey hairlines when Y changes
(verified on camera 2026-12-12); --luma opts back into the full look.
"""
from __future__ import annotations

import argparse
import math
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src" / "a7r3-creative-look-lut" / "src"))
from sony_lut.camcore_lut import (  # noqa: E402
    CHROMA_AXIS, LUMA_AXIS, build_parity_permutation, clamp_luma_endpoint,
    clamp_signed7, decode_lut_405, pack_sample,
)

Ycbcr = tuple[float, float, float]


def ycbcr_to_rgb(y: float, cb: float, cr: float) -> Ycbcr:
    return (y + 1.402 * cr, y - 0.344136 * cb - 0.714136 * cr, y + 1.772 * cb)


def rgb_to_ycbcr(r: float, g: float, b: float) -> Ycbcr:
    y = 0.299 * r + 0.587 * g + 0.114 * b
    return (y, (b - y) / 1.772, (r - y) / 1.402)


def rec709_to_cineon(v: float) -> float:
    """将 Rec.709 (gamma 2.4) 归一化值预映射到标准 Kodak Cineon Film Log (0..1)。"""
    lin = max(0.0, v) ** 2.4
    b = 10.0 ** ((95.0 - 685.0) / 300.0)
    cv = (685.0 + 300.0 * math.log10(lin * (1.0 - b) + b)) / 1023.0
    return min(1.0, max(0.0, cv))


class Cube:
    def __init__(self, path: Path):
        self.size = 0
        self.lo = (0.0, 0.0, 0.0)
        self.hi = (1.0, 1.0, 1.0)
        self.title = ""
        data: list[float] = []
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            parts = line.split()
            kw = parts[0].upper()
            if kw == "LUT_3D_SIZE":
                self.size = int(parts[1])
            elif kw == "DOMAIN_MIN":
                self.lo = tuple(float(x) for x in parts[1:4])
            elif kw == "DOMAIN_MAX":
                self.hi = tuple(float(x) for x in parts[1:4])
            elif kw == "LUT_3D_INPUT_RANGE":
                self.lo = (float(parts[1]),) * 3
                self.hi = (float(parts[2]),) * 3
            elif kw == "TITLE":
                self.title = line[5:].strip().strip('"')
            elif kw in ("LUT_1D_SIZE", "LUT_1D_INPUT_RANGE"):
                raise SystemExit(f"{path}: unsupported keyword {kw} (3D cubes only)")
            else:
                if len(parts) != 3:
                    raise SystemExit(f"{path}: bad data line: {line!r}")
                data.extend(float(x) for x in parts)
        if not self.size:
            raise SystemExit(f"{path}: no LUT_3D_SIZE")
        if len(data) != self.size ** 3 * 3:
            raise SystemExit(f"{path}: {len(data) // 3} points, expected {self.size ** 3}")
        self.data = data

    def sample(self, r: float, g: float, b: float) -> Ycbcr:
        n = self.size
        pos = []
        for v, lo, hi in zip((r, g, b), self.lo, self.hi):
            t = (v - lo) / (hi - lo) if hi > lo else 0.0
            pos.append(min(n - 1.0, max(0.0, t * (n - 1))))
        i = [int(p) for p in pos]
        i = [min(n - 2, x) for x in i]
        f = [p - x for p, x in zip(pos, i)]
        out = [0.0, 0.0, 0.0]
        for dr in (0, 1):
            for dg in (0, 1):
                for db in (0, 1):
                    w = ((f[0] if dr else 1 - f[0]) * (f[1] if dg else 1 - f[1])
                         * (f[2] if db else 1 - f[2]))
                    idx = ((i[0] + dr) + n * ((i[1] + dg) + n * (i[2] + db))) * 3
                    for k in range(3):
                        out[k] += w * self.data[idx + k]
        return (out[0], out[1], out[2])


def build_table(cube: Cube, scale: float = 1.0, luma: bool = True, cineon: bool = False):
    words = [0] * 405
    perm = build_parity_permutation()
    clipped = endpoint = 0
    maxd = [0, 0, 0]
    i = 0
    for yi, y in enumerate(LUMA_AXIS):
        for cb in CHROMA_AXIS:
            for cr in CHROMA_AXIS:
                r, g, b = (min(255.0, max(0.0, v)) / 255.0
                           for v in ycbcr_to_rgb(y, cb, cr))
                # reference is the gamut-clamped input: grid corners can lie outside RGB, and the
                # clamp itself must not leak into the delta (only the look may)
                y0, cb0, cr0 = rgb_to_ycbcr(r * 255.0, g * 255.0, b * 255.0)
                if cineon:
                    ro, go, bo = cube.sample(rec709_to_cineon(r), rec709_to_cineon(g), rec709_to_cineon(b))
                else:
                    ro, go, bo = cube.sample(r, g, b)
                yo, cbo, cro = rgb_to_ycbcr(ro * 255.0, go * 255.0, bo * 255.0)
                d = [round((yo - y0) * scale), round((cbo - cb0) * scale),
                     round((cro - cr0) * scale)]
                if not luma:
                    d[0] = 0   # mid-frame restore tears show as luma hairlines; chroma-only looks avoid them
                for k in range(3):
                    maxd[k] = max(maxd[k], abs(d[k]))
                    if abs(d[k]) > 63:
                        clipped += 1
                dy = clamp_luma_endpoint(yi, clamp_signed7(d[0]))
                if dy != d[0]:
                    endpoint += 1
                words[perm[i]] = pack_sample((dy, clamp_signed7(d[1]), clamp_signed7(d[2])))
                i += 1
    return words, {"clipped": clipped, "endpoint": endpoint, "max_delta": maxd}


def apply_table(samples, yv: int, cb: int, cr: int):
    fy = min(4.0, max(0.0, yv / 64.0))
    fc = min(8.0, max(0.0, (cb + 128) / 32.0))
    fr = min(8.0, max(0.0, (cr + 128) / 32.0))
    iy, ic, ir = min(3, int(fy)), min(7, int(fc)), min(7, int(fr))
    ty, tc, tr = fy - iy, fc - ic, fr - ir
    d = [0.0, 0.0, 0.0]
    for dy in (0, 1):
        for dc in (0, 1):
            for dr in (0, 1):
                w = (ty if dy else 1 - ty) * (tc if dc else 1 - tc) * (tr if dr else 1 - tr)
                s = samples[((iy + dy) * 9 + (ic + dc)) * 9 + (ir + dr)]
                for k in range(3):
                    d[k] += w * s[k]
    return (max(0, min(255, yv + round(d[0]))),
            max(-128, min(127, cb + round(d[1]))),
            max(-128, min(127, cr + round(d[2]))))


def preview_png(samples, path: Path):
    from PIL import Image
    w, h = 512, 256
    before = Image.new("RGB", (w, h))
    after = Image.new("RGB", (w, h))
    pb, pa = before.load(), after.load()
    for y in range(h):
        for x in range(w):
            if y < h // 2:                      # chroma sweep at mid luma, like the emulator chart
                t = x / (w - 1)
                yv, cb, cr = 128, round(-128 + 255 * t), round(-128 + 255 * t)
            elif y < h * 3 // 4:                # grey ramp
                yv, cb, cr = round(16 + 219 * x / (w - 1)), 0, 0
            else:                               # saturated bars
                bar = min(7, x * 8 // w)
                yv, cb, cr = [(235, 0, 0), (210, -112, 18), (170, 38, -112), (145, -74, -94),
                              (106, 74, 94), (81, -38, 112), (41, 112, -18), (16, 0, 0)][bar]
            r, g, b = (min(255, max(0, round(v))) for v in ycbcr_to_rgb(yv, cb, cr))
            pb[x, y] = (r, g, b)
            y2, c2, r2 = apply_table(samples, yv, cb, cr)
            r, g, b = (min(255, max(0, round(v))) for v in ycbcr_to_rgb(y2, c2, r2))
            pa[x, y] = (r, g, b)
    canvas = Image.new("RGB", (w * 2 + 8, h), (32, 32, 32))
    canvas.paste(before, (0, 0))
    canvas.paste(after, (w + 8, 0))
    canvas.save(path)


def preview_photo(samples, src: Path, dst: Path):
    """用实拍样张生成左右对比图（左原图 / 右 A7R3 405点硬件LUT），自动等比缩放到宽<=640。"""
    from PIL import Image
    im = Image.open(src).convert("RGB")
    if im.width > 640:
        im = im.resize((640, max(1, round(im.height * 640 / im.width))), Image.Resampling.LANCZOS)
    after = Image.new("RGB", im.size)
    pb, pa = im.load(), after.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b = pb[x, y]
            yv, cb, cr = rgb_to_ycbcr(float(r), float(g), float(b))
            y2, c2, r2 = apply_table(samples, round(yv), round(cb), round(cr))
            pa[x, y] = tuple(min(255, max(0, round(v))) for v in ycbcr_to_rgb(y2, c2, r2))
    canvas = Image.new("RGB", (im.width * 2 + 8, im.height), (24, 24, 24))
    canvas.paste(im, (0, 0))
    canvas.paste(after, (im.width + 8, 0))
    canvas.save(dst)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cube", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=Path("a7r_lut.bin"))
    ap.add_argument("--preview", type=Path)
    ap.add_argument("--photo", type=Path,
                    help="use a real JPEG/PNG photo for --preview instead of the synthetic chart")
    ap.add_argument("--scale", type=float, default=1.0,
                    help="multiply deltas (tame a look the 405-point grid cannot hold)")
    ap.add_argument("--push", action="store_true",
                    help="upload the .bin to the camera over USB; camera must be on USB and awake")
    ap.add_argument("--slot", type=int, default=None, choices=[0, 1],
                    help="which persistent LUT slot to write: 0 -> /setting/a7r_lut0.bin, 1 -> /setting/a7r_lut1.bin (default: legacy /setting/a7r_lut.bin)")
    ap.add_argument("--luma", action="store_true",
                    help="keep luma deltas (full look, but mid-frame restore tears show as grey hairlines on the camera)")
    ap.add_argument("--cineon", action="store_true",
                    help="pre-map Rec.709 input into Cineon Film Log before sampling (for 2383/3513 print film LUTs)")
    a = ap.parse_args()
    cube = Cube(a.cube)
    words, rep = build_table(cube, a.scale, a.luma, a.cineon)
    payload = struct.pack("<405I", *words)
    decode_lut_405(payload)                      # raises if any packed word is invalid
    a.out.write_bytes(payload)
    print(f"{a.cube.name}: size {cube.size}^3, title {cube.title!r}")
    print(f"wrote {a.out} ({len(payload)} B); clipped components {rep['clipped']}/1215, "
          f"endpoint clamps {rep['endpoint']}, max |delta| Y/Cb/Cr {rep['max_delta']}")
    if rep["clipped"]:
        print("warning: look exceeds the signed-7-bit delta range; consider --scale < 1")
    if a.preview:
        samples = decode_lut_405(payload)
        if a.photo:
            preview_photo(samples, a.photo, a.preview)
        else:
            preview_png(samples, a.preview)
        print("preview", a.preview)
    if a.push:
        sys.path.insert(0, str(ROOT / "tools" / "svc"))
        import svc_auto
        import time
        import hashlib
        if not (svc_auto.in_service_mode() and Path(svc_auto.LOCK).exists()):
            svc_auto.restore_driver()
            print("daemon", svc_auto.start_daemon())
            time.sleep(2)
        print(svc_auto.send("term on", "term", 20))
        # the service push only accepts /tmp_bt/ staging; copy into /tmp from the camera side
        print(svc_auto.send("sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt", "sh!", 20))
        line = svc_auto.send(f'push "{a.out.resolve()}" /tmp_bt/stage', "push", 90)
        print(line)
        if not line or " OK " not in line:
            print("push failed (first USB attempt often fails: run again); nothing on the camera was changed")
            return 1
        want = hashlib.sha1(a.out.read_bytes()).hexdigest()
        if a.slot is not None:
            persist = f"/setting/a7r_lut{a.slot}.bin"
            tmp = f"/tmp/a7r_lut{a.slot}.bin"
        else:
            persist = "/setting/a7r_lut.bin"
            tmp = "/tmp/a7r_lut.bin"
        out = svc_auto.send(f"sh! cp /tmp_bt/stage {persist}; cp /tmp_bt/stage {tmp}; sync; busybox sha1sum {persist}", "sh!", 30)
        print(out)
        if not out or want not in out:
            print("copy/verify failed; file not usable")
            return 1
        print(f"pushed to camera {persist} (persistent) + {tmp}; pick 自定义 in the menu (re-select to toggle slots)")
        if cube.title:
            name_bytes = cube.title[:10].encode("utf-8")[:32]   # camera renders UTF-8; cap ~10 chars
            name_local = a.out.with_suffix(".name")
            name_local.write_bytes(name_bytes)
            name_path = persist.replace(".bin", ".name")
            svc_auto.send(f'push "{name_local.resolve()}" /tmp_bt/lutname', "push", 30)
            svc_auto.send(f"sh! cp /tmp_bt/lutname {name_path}; sync", "sh!", 15)
            print(f"  description: {cube.title!r} -> {name_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
