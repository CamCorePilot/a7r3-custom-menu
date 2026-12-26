#!/usr/bin/env python
"""Desktop preview of the A7R III v7 menu page.

Compiles the camera's own page renderer (src/a7r3-native-ui/menu-ui/graphics.c + the generated menu data) for the
desktop with a recording backend (tools/preview/harness.c), asks it for the labels of some scenes and draws them
on a 640x480 black plane. The layout, texts, truncation and colours therefore come from the real code and cannot
drift from the camera; only the font differs (SimHei stands in for the camera's MYingHei: its Latin letters are
half-width like the camera's). Text is drawn 4x larger and averaged down, so glyphs sit at sub-pixel positions.

  python tools/preview/preview.py                      quick page + first group of every category -> build/preview
  python tools/preview/preview.py --scene q5           quick grid, cell 5 selected
  python tools/preview/preview.py --scene l2.3.0.4     category 2, group 3, first row 0, row 4 selected
  python tools/preview/preview.py --scene p1.1.5.5     option picker of item 1 (ISO) opened from tab 1: highlight on option 5, camera value option 5
  python tools/preview/preview.py --all-groups         first page of every group of every category
  options: --scale 2 (bigger pictures), --boxes (label boxes, overflowing ones in red), --out DIR, --bg R,G,B
  scenes with a photo in tools/preview/ref also get cmp_<scene>.png (photo | preview) at --scale 1
  --audit lists the labels whose text the camera engine would cut with "..." (text + half an em must fit the box)

Glyph widths follow the camera font as measured in the emulator (ASCII 0.5 em, space 0.3 em, CJK and symbols 1 em, see dumps/emu/glyphs.md); block glyphs
(`▎ ▌ █ ...`) are drawn as rectangles, symbols SimHei lacks come from MS Gothic. Never trust this font for glyph coverage: only the emulator shows the real font.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
UI = ROOT / "src" / "a7r3-native-ui" / "menu-ui"
REF = Path(__file__).resolve().parent / "ref"
ZIG = ROOT / "tools" / "zig" / "zig-x86_64-windows-0.17.1" / "zig.exe"
FONTS = [r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\msyh.ttc"]
FALLBACK = r"C:\Windows\Fonts\msgothic.ttc"   # drawn for symbols SimHei lacks (the camera font has them: see dumps/emu/glyphs.md)
SS = 4              # supersampling factor
DY = {16: -1.25, 20: -0.3, 24: 0.2, 22: -1.05, 30: -1.0, 36: -1.1}   # vertical correction in plane px per font size (16/20/24 calibrated against photos, 22/30/36 against the emulator replay)


def dy(size):
    """linear between the calibrated sizes; above 24 px a guess of +0.1 px per px of size (not calibrated: the camera font at 26..36 px was never photographed)"""
    pts = sorted(DY.items())
    if size >= pts[-1][0]:
        return pts[-1][1] + 0.1 * (size - pts[-1][0])
    for (s0, v0), (s1, v1) in zip(pts, pts[1:]):
        if size <= s1:
            return v0 + (v1 - v0) * (size - s0) / (s1 - s0)
    return pts[0][1]
# block glyphs of the camera font (measured in the emulator, dumps/emu/glyphs.md): one em advance, ink = this part of the em square
BLOCKS = {"█": (0, 0, 1, 1), "▌": (0, 0, 0.5, 1), "▎": (0, 0, 0.25, 1), "▏": (0, 0, 0.125, 1), "▁": (0, 0.875, 1, 1), "▔": (0, 0, 1, 0.125)}
RULE_PX = {}   # stroke of "─" in plane px per font size (filled in from emulator measurements; default size / 16)
DEFAULT_SCENES = ["q0", "q5", "l1.0.0.0", "l2.0.0.0", "l3.0.0.0", "l4.0.0.0", "l5.0.0.0", "l6.0.0.0"]


def build(out: Path, ui_first=None, defs=()) -> Path:
    exe = out / "harness.exe"
    srcs = [Path(__file__).with_name("harness.c"), UI / "graphics.c", UI / "graphics.h", UI / "v7_menu_data.c", UI / "v7_menu_data.h", UI / "quick_edit.c", UI / "quick_edit.h", UI / "option_pick.c", UI / "option_pick.h", UI / "menu_snapshot.h"] + ([ui_first / "graphics.c"] if ui_first else [])
    if exe.exists() and exe.stat().st_mtime >= max(s.stat().st_mtime for s in srcs):
        return exe
    (out / "tmp").mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, ZIG_GLOBAL_CACHE_DIR=str(out / "zg"), ZIG_LOCAL_CACHE_DIR=str(out / "zl"), TMP=str(out / "tmp"), TEMP=str(out / "tmp"))
    cmd = [str(ZIG), "cc", "-target", "x86-windows-gnu", "-O1", "-Wall", "-Wno-unused-function"] + ["-D" + d for d in defs] + (["-I", str(ui_first)] if ui_first else []) + ["-I", str(UI),
           str(srcs[0]), str(UI / "v7_menu_data.c"), str(UI / "quick_edit.c"), str(UI / "option_pick.c"), "-o", str(exe)]
    r = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit("harness build failed:\n" + r.stdout + r.stderr)
    return exe


def run(exe: Path, out: Path, args):
    js = out / "scenes.json"
    r = subprocess.run([str(exe), str(js)] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        sys.exit("harness failed (%d): %s" % (r.returncode, r.stderr.strip()))
    return json.loads(js.read_text(encoding="utf-8"))


class Fonts:
    def __init__(self, path=None):
        cands = ([path] if path else []) + FONTS
        self.path = next((p for p in cands if p and Path(p).exists()), None)
        if not self.path:
            sys.exit("no CJK font found; pass --font PATH")
        self.cache = {}

    def get(self, px, fallback=False):
        key = (px, fallback)
        if key not in self.cache:
            self.cache[key] = ImageFont.truetype(FALLBACK if fallback else self.path, px)
        return self.cache[key]

    def has(self, ch):
        if ch not in self.cache:
            f32 = self.get(32)
            self.cache[ch] = glyph_bytes(f32, ch) != glyph_bytes(f32, "\uffff")
        return self.cache[ch]


def glyph_bytes(f, ch):
    im = Image.new("L", (80, 80), 0)
    ImageDraw.Draw(im).text((8, 8), ch, font=f, fill=255)
    return im.tobytes()


def rect(img, d, box, rgb, a=255):
    """filled rectangle; a < 255 blends it over what is already there (font colour alpha: translucent bands)"""
    if a >= 255:
        d.rectangle(box, fill=tuple(rgb))
        return
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, img.width - 1), min(y1, img.height - 1)
    if x1 >= x0 and y1 >= y0:
        patch = img.crop((x0, y0, x1 + 1, y1 + 1))
        img.paste(Image.blend(patch, Image.new("RGB", patch.size, tuple(rgb)), a / 255.0), (x0, y0))


def render(scene, scale, fonts, boxes, bg=(0, 0, 0)):
    k = scale * SS
    big = Image.new("RGB", (640 * k, 480 * k), bg)
    d = ImageDraw.Draw(big)
    over, rects, cut = [], [], []
    for L in scene["labels"]:
        f = fonts.get(L["size"] * k)
        x, y, w, h = (L[n] * k for n in ("x", "y", "w", "h"))
        asc, desc = f.getmetrics()
        txt = L["text"]
        ff = fonts.get(L["size"] * k, True)

        em = L["size"] * k

        def adv(c):   # advances of the camera font, measured in the emulator: ASCII half an em, space 0.3 em, Latin-1 etc. half (but not "±"), the rest one em
            if c == " ":
                return em * 0.3
            return em * 0.5 if ord(c) < 128 or (ord(c) < 0x800 and c != "±") else em

        def width(t):
            return sum(adv(c) for c in t)
        tw = width(txt)
        pad = 0.6 * em + 2   # the engine wants about 0.6 em + 2 px behind a text (emulator: 4 CJK chars at 20 px need 92 px, 88 gives dots; 30 px text with 16 px spare gave dots)
        clipped = tw + (pad if L.get("trunc") else 0) > w + 0.01
        if clipped and L.get("trunc"):   # label truncation flag: the engine keeps the longest prefix that fits with "..." (3 half-width dots) and the padding
            while txt and width(txt) + 1.5 * em + pad > w + 0.01:
                txt = txt[:-1]
            cut.append((L["text"], txt, round((width(L["text"]) + pad) / k), round(w / k)))
            txt += "..."
            tw, clipped = width(txt), False
        ax = x
        base = y + (h - (asc + desc)) / 2.0 + dy(L["size"]) * k + asc
        for c in txt:   # per character: block glyphs are rectangles, symbols missing in SimHei come from the fallback font
            if c == "─":   # box-drawing hairline: a bar through the middle of the em square (stroke = RULE_PX[size], measured in the emulator; 1 px at 16 px)
                top = y + (h - em) / 2.0 - k
                t = max(k, RULE_PX.get(L["size"], max(1, round(L["size"] / 16))) * k)
                mid = y + h / 2.0 + 0.5 * k   # emulator: the line sits 0.5 px below the middle of the LABEL box (not of the em square)
                d.rectangle([ax, mid - t / 2.0, ax + em - 1, mid + t / 2.0 - 1], fill=tuple(L["rgb"]))
                ax += em
                continue
            if c in BLOCKS:
                x0, y0, x1, y1 = BLOCKS[c]
                top = y + (h - em) / 2.0 - k   # the camera centres the em square in the box, one pixel high
                rect(big, d, [ax + x0 * em, top + y0 * em, ax + x1 * em - 1, top + y1 * em - 1], L["rgb"], L.get("a", 255))
                ax += em
                continue
            g = f if fonts.has(c) else ff
            d.text((ax, base), c, font=g, fill=tuple(L["rgb"]), anchor="ls")
            ax += adv(c)
        if clipped:
            over.append((L["text"], round(tw / k), round(w / k)))
        rects.append((x / SS, y / SS, w / SS, h / SS, clipped))
    img = big.resize((640 * scale, 480 * scale), Image.BOX)
    if boxes:
        d2 = ImageDraw.Draw(img)
        for x, y, w, h, bad in rects:
            d2.rectangle([x, y, x + w, y + h], outline=(255, 40, 40) if bad else (70, 70, 70))
    return img, over, cut


def sheet(images, names, cols, scale):
    cap = 22
    tw, th = int(640 * scale), int(480 * scale)
    rows = (len(images) + cols - 1) // cols
    s = Image.new("RGB", (cols * (tw + 8) + 8, rows * (th + cap + 8) + 8), (28, 28, 28))
    d = ImageDraw.Draw(s)
    f = ImageFont.truetype(FONTS[0] if Path(FONTS[0]).exists() else FONTS[1], 14)
    for i, (im, nm) in enumerate(zip(images, names)):
        x, y = 8 + (i % cols) * (tw + 8), 8 + (i // cols) * (th + cap + 8)
        s.paste(im.resize((tw, th), Image.LANCZOS), (x, y + cap))
        d.rectangle([x - 1, y + cap - 1, x + tw, y + cap + th], outline=(90, 90, 90))
        d.text((x, y + 2), nm, font=f, fill=(200, 200, 200))
    return s


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scene", action="append", help="q<row>, l<rail>.<group>.<top>.<row> or p<rail>.<item>.<cursor>[.<current>]; repeatable")
    ap.add_argument("--all-groups", action="store_true", help="first page of every group of every category")
    ap.add_argument("--out", default=str(ROOT / "build" / "preview"))
    ap.add_argument("--scale", type=int, default=1)
    ap.add_argument("--sheet-scale", type=float, default=0.75)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--boxes", action="store_true")
    ap.add_argument("--audit", action="store_true", help="list the labels whose text the engine would cut with an ellipsis")
    ap.add_argument("--ui", help="directory whose graphics.c replaces the camera one (experiments); v7_menu_data stays the real one")
    ap.add_argument("-D", dest="defs", action="append", default=[], help="NAME[=VALUE] for the harness build, repeatable")
    ap.add_argument("--font")
    ap.add_argument("--bg", default="0,0,0", help="background R,G,B (the LCD itself is black)")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    exe = build(out, Path(a.ui) if a.ui else None, a.defs)
    scenes = a.scene or list(DEFAULT_SCENES)
    if a.all_groups:
        cat = run(exe, out, ["--catalog"])
        scenes = ["q0"] + ["l%d.%d.0.0" % (ci + 1, gi) for ci, c in enumerate(cat["cats"]) for gi in range(len(c["groups"]))] + ["l6.0.0.0"]
    data = run(exe, out, scenes)
    fonts = Fonts(a.font)
    chars = sorted({ch for sc in data for L in sc["labels"] for ch in L["text"] if ch.strip()})
    f32, nd = fonts.get(32), glyph_bytes(fonts.get(32), "￿")
    missing = [ch for ch in chars if glyph_bytes(f32, ch) == nd]
    if missing:
        print("  warning: %s has no glyph for %s (drawn as boxes here)" % (Path(fonts.path).name, " ".join(missing)))
    imgs, names, total_over = [], [], 0
    refs = json.loads((REF / "refs.json").read_text(encoding="utf-8")) if (REF / "refs.json").exists() else {}
    for sc in data:
        im, over, cut = render(sc, a.scale, fonts, a.boxes, tuple(int(v) for v in a.bg.split(",")))
        if a.audit:
            for full, shown, need, box in cut:
                print("  truncated in %s: %r -> %r (needs %d px, box %d px)" % (sc["scene"], full, shown, need, box))
        im.save(out / ("scene_%s.png" % sc["scene"].replace(".", "-")))
        imgs.append(im)
        names.append(sc["scene"])
        ref = refs.get(sc["scene"])
        if ref and a.scale == 1:   # reference photo of the real LCD on the left, preview on the right
            both = Image.new("RGB", (1280, 480))
            both.paste(Image.open(REF / ref).convert("RGB"), (0, 0))
            both.paste(im, (640, 0))
            both.save(out / ("cmp_%s.png" % sc["scene"].replace(".", "-")))
        for text, tw, w in over:
            total_over += 1
            print("  too wide in %s: %r needs %d px, box %d px" % (sc["scene"], text, tw, w))
    sh = sheet(imgs, names, a.cols, a.sheet_scale / a.scale)
    sh.save(out / "sheet.png")
    print("%d scenes -> %s (sheet.png, scene_*.png); %d labels wider than their box; font %s" % (len(data), out, total_over, Path(fonts.path).name))


if __name__ == "__main__":
    main()
