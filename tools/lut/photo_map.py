#!/usr/bin/env python3
"""Map where the hardware LUT cast (a red tint) reached each JPEG of a test shoot.

usage: .venv/Scripts/python.exe tools/lut/photo_map.py photos [GX GY]

The least red photo is the baseline, the mean of the three reddest is "fully red"; every other photo
is printed as a GX x GY grid of digits: 0 = tile looks like the baseline, 9 = like the fully red ones,
'.' = the scene cannot show red there (baseline and full red differ by less than 10).
Needs the scene to stay the same between shots (tripod or a still desk).
"""
import glob, os, sys
import numpy as np
from PIL import Image


def load(f):
    im = Image.open(f)
    im.draft("RGB", (1000, 700))
    return np.asarray(im.convert("RGB").resize((640, 427)), dtype=np.float32)


def red(a):
    return a[..., 0] - (a[..., 1] + a[..., 2]) / 2


def tiles(d, gx, gy):
    h, w = d.shape
    return np.array([[d[y * h // gy:(y + 1) * h // gy, x * w // gx:(x + 1) * w // gx].mean() for x in range(gx)] for y in range(gy)])


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "photos"
    gx, gy = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (24, 12)
    fs = sorted(glob.glob(os.path.join(folder, "*.JPG")) + glob.glob(os.path.join(folder, "*.jpg")))
    if len(fs) < 4:
        sys.exit("need at least 4 JPEGs in " + folder)
    reds = [red(load(f)) for f in fs]
    means = [r.mean() for r in reds]
    order = np.argsort(means)
    base = reds[order[0]]
    full = np.mean([reds[i] for i in order[-3:]], axis=0) - base
    F = tiles(full, gx, gy)
    print("baseline", os.path.basename(fs[order[0]]), "fully red =", [os.path.basename(fs[i]) for i in order[-3:]])
    for f, r in zip(fs, reds):
        D = tiles(r - base, gx, gy)
        usable = F >= 10
        frac = float(np.clip(D[usable] / F[usable], 0, 1).mean()) if usable.any() else 0.0
        print("%s  red fraction of the picture %.0f %%" % (os.path.basename(f), 100 * frac))
        for d, q in zip(D, F):
            print("  " + "".join("." if v < 10 else str(max(0, min(9, int(round(9 * x / v))))) for x, v in zip(d, q)))


if __name__ == "__main__":
    main()
