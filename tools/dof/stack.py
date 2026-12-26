"""PC-side focus stacker: align (optional) + per-pixel sharpness-weighted fusion of a focus series.

  python tools/dof/stack.py DIR_OR_FILES... -o out.jpg [--align] [--no-pyramid] [--heatmaps]

The camera cannot do the fusion (no compute budget), so the series comes off the card and this script
produces the all-sharp composite. Weights = local Laplacian energy, smoothed; fusion = Laplacian pyramid
(default) or smoothed-weight average. --align registers handheld frames with ECC before fusing.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np


def sharpness(gray: np.ndarray) -> np.ndarray:
    lap = cv2.Laplacian(gray, cv2.CV_32F, ksize=3)
    return cv2.GaussianBlur(lap * lap, (0, 0), 3)


def align(ref: np.ndarray, img: np.ndarray) -> np.ndarray:
    warp = np.eye(2, 3, dtype=np.float32)
    try:
        _, warp = cv2.findTransformECC(ref, img, warp, cv2.MOTION_AFFINE,
                                       (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-5))
    except cv2.error:
        return img
    return cv2.warpAffine(img, warp, (ref.shape[1], ref.shape[0]),
                          flags=cv2.INTER_LINEAR + cv2.WARP_INVERSE_MAP)


def fuse(images: list[np.ndarray], weights: list[np.ndarray], pyramid: bool) -> np.ndarray:
    if not pyramid:
        w = np.stack(weights)
        w = np.stack([cv2.GaussianBlur(x, (0, 0), 5) for x in w])
        w /= np.maximum(w.sum(axis=0, keepdims=True), 1e-6)
        return np.clip((np.stack(images) * w[..., None]).sum(axis=0), 0, 255).astype(np.uint8)
    levels = 5
    gp = [[img.astype(np.float32)] for img in images]
    wp = [[w] for w in weights]
    for _ in range(levels):
        gp = [g + [cv2.pyrDown(g[-1])] for g in gp]
        wp = [w + [cv2.pyrDown(w[-1])] for w in wp]
    lp = []
    for g in gp:
        l = [g[-1]]
        for i in range(len(g) - 2, -1, -1):
            up = cv2.pyrUp(g[i + 1], dstsize=(g[i].shape[1], g[i].shape[0]))
            l.insert(0, g[i] - up)
        lp.append(l)
    out = []
    for lev in range(levels + 1):
        w = np.stack([w[lev] for w in wp])
        w = np.stack([cv2.GaussianBlur(x, (0, 0), 2) for x in w])
        w /= np.maximum(w.sum(axis=0, keepdims=True), 1e-6)
        out.append((np.stack([l[lev] for l in lp]) * w[..., None]).sum(axis=0))
    for i in range(levels - 1, -1, -1):
        out[i] += cv2.pyrUp(out[i + 1], dstsize=(out[i].shape[1], out[i].shape[0]))
    return np.clip(out[0], 0, 255).astype(np.uint8)


def imread(path: Path) -> np.ndarray:
    """cv2.imread fails on non-ASCII paths on Windows; decode with PIL instead."""
    from PIL import Image
    return cv2.cvtColor(np.array(Image.open(path).convert("RGB")), cv2.COLOR_RGB2BGR)


def stack(paths: list[Path], do_align: bool, pyramid: bool, max_side: int = 0):
    imgs = [imread(p) for p in paths]
    if max_side:
        out = []
        for im in imgs:
            h, w = im.shape[:2]
            k = max_side / max(h, w)
            out.append(cv2.resize(im, (int(w * k), int(h * k)), interpolation=cv2.INTER_AREA) if k < 1 else im)
        imgs = out
    if any(i is None for i in imgs):
        raise SystemExit("unreadable image in series")
    grays = [cv2.cvtColor(i, cv2.COLOR_BGR2GRAY) for i in imgs]
    if do_align:
        small = [cv2.resize(g, None, fx=0.25, fy=0.25) for g in grays]
        for i in range(1, len(imgs)):
            w = align(small[0], small[i])
            full = np.eye(2, 3, dtype=np.float32)
            full[0, 2] = w[0, 2] * 4
            full[1, 2] = w[1, 2] * 4
            full[0, 0], full[0, 1], full[1, 0], full[1, 1] = w[0, 0], w[0, 1], w[1, 0], w[1, 1]
            imgs[i] = cv2.warpAffine(imgs[i], full, (imgs[0].shape[1], imgs[0].shape[0]))
            grays[i] = cv2.cvtColor(imgs[i], cv2.COLOR_BGR2GRAY)
    sh = [sharpness(g) for g in grays]
    scores = [float(s.mean()) for s in sh]
    w = [s / max(s.max(), 1e-6) for s in sh]
    out = fuse(imgs, w, pyramid)
    return out, scores, w


def selftest() -> int:
    rng = np.random.default_rng(7)
    base = rng.integers(0, 255, (256, 256, 3), dtype=np.uint8)
    base = cv2.GaussianBlur(base, (0, 0), 1)
    series, regions = [], [(slice(0, 128), slice(0, 128)), (slice(0, 128), slice(128, 256)),
                           (slice(128, 256), slice(0, 256))]
    for k, reg in enumerate(regions):
        img = cv2.GaussianBlur(base, (0, 0), 4)
        img[reg] = base[reg]                      # one region sharp per frame
        series.append(img)
    paths = []
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        for i, img in enumerate(series):
            p = Path(td) / f"f{i}.png"
            cv2.imwrite(str(p), img)
            paths.append(p)
        out, scores, _ = stack(paths, False, True, 0)
    g = cv2.cvtColor(out, cv2.COLOR_BGR2GRAY)
    ok = True
    for reg in regions:
        got = float(sharpness(g)[reg].mean())
        want = float(sharpness(cv2.cvtColor(base, cv2.COLOR_BGR2GRAY))[reg].mean())
        print(f"region sharpness {got:.1f} vs ideal {want:.1f}")
        ok &= got > 0.5 * want
    print("selftest", "ok" if ok else "FAIL")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("inputs", nargs="*", type=Path)
    ap.add_argument("-o", "--out", type=Path, default=Path("stacked.jpg"))
    ap.add_argument("--align", action="store_true")
    ap.add_argument("--no-pyramid", action="store_true")
    ap.add_argument("--heatmaps", action="store_true")
    ap.add_argument("--max-side", type=int, default=0,
                    help="downscale inputs to this long edge before fusing (42 MP x 30 frames is heavy)")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    paths: list[Path] = []
    for p in a.inputs:
        if p.is_dir():
            paths += sorted(q for q in p.iterdir() if q.suffix.lower() in (".jpg", ".jpeg", ".png"))
        else:
            paths.append(p)
    if len(paths) < 2:
        raise SystemExit("need at least two frames")
    out, scores, w = stack(paths, a.align, not a.no_pyramid, a.max_side)
    cv2.imwrite(str(a.out), out)
    for p, s in zip(paths, scores):
        print(f"{p.name}: sharpness {s:.2f}")
    print("wrote", a.out)
    if a.heatmaps:
        for p, x in zip(paths, w):
            hm = cv2.applyColorMap((x / max(x.max(), 1e-6) * 255).astype(np.uint8), cv2.COLORMAP_JET)
            cv2.imwrite(str(a.out.with_name(p.stem + "_weight.png")), hm)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
