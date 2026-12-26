#!/usr/bin/env python3
"""Build v5_data.json + report from decoded Sony A7R III settings tree."""
import json, re, sys
from pathlib import Path

GLYPH = re.compile(r"[\uE000-\uF8FF]+")
WS = re.compile(r"\s+")
CURATED = ["DriveMode","FocusMode","FocusArea","MeteringMode","ISOSensitivity","WhiteBalance","CreativeStyle","DRO_Auto_HDR","StlImageRecordFormat","RawFileType","StlImageJPEGQuality","StillImageSize","StlImageAspectRatio","FlashMode","SilentShutter","StillSteadyShot","FaceAFSettings","CustomPeakingLevel","CustomPeakingColor","Zebra","CustomGridLine","CustomAutoReview","CustomStillShutterType","CustomFrontCurtainShutter","CustomFinderLCD","SetupLCDBrightness","SetupAudioSignals","AirplaneMode","StillAFIlluminator","BracketSetting"]
SHORT = {"DriveMode":"驱动","FocusMode":"对焦模式","FocusArea":"对焦区域","MeteringMode":"测光","ISOSensitivity":"ISO","WhiteBalance":"白平衡","CreativeStyle":"创意风格","DRO_Auto_HDR":"DRO/HDR","StlImageRecordFormat":"文件格式","RawFileType":"RAW类型","StlImageJPEGQuality":"JPEG质量","StillImageSize":"JPEG尺寸","StlImageAspectRatio":"纵横比","FlashMode":"闪光模式","SilentShutter":"静音拍摄","StillSteadyShot":"防抖","FaceAFSettings":"脸/眼AF","CustomPeakingLevel":"峰值","CustomPeakingColor":"峰值颜色","Zebra":"斑马纹","CustomGridLine":"网格线","CustomAutoReview":"自动查看","CustomStillShutterType":"快门类型","CustomFrontCurtainShutter":"电子前帘","CustomFinderLCD":"取景/屏幕","SetupLCDBrightness":"屏幕亮度","SetupAudioSignals":"提示音","AirplaneMode":"飞行模式","StillAFIlluminator":"AF照明","BracketSetting":"包围设置"}
DEMO = {"DriveMode":"Single","FocusMode":"Continuous","FocusArea":"Wide","MeteringMode":"Multi","ISOSensitivity":"AUTO","WhiteBalance":"Auto","CreativeStyle":"Standard","DRO_Auto_HDR":"D-Range","StlImageRecordFormat":"RAW & JPEG","StlImageJPEGQuality":"Extra fine","StillImageSize":"L:","SilentShutter":"Off","StillSteadyShot":"On","FlashMode":"Off","CustomGridLine":"Off","CustomPeakingLevel":"Mid","CustomPeakingColor":"White","ExposureCompensation":"＋0.3"}
# read off this camera's screen on 2026-12-08 (still image mode); everything else in DEMO is still illustrative
REAL = ["DriveMode","FocusMode","FocusArea","MeteringMode","ISOSensitivity","WhiteBalance","CreativeStyle","DRO_Auto_HDR","StlImageRecordFormat","StlImageJPEGQuality","StillImageSize","ExposureCompensation"]

def clean(s):
    if not s: return ""
    return WS.sub(" ", GLYPH.sub("", str(s))).strip()

def pick_match(entry, item_e):
    matches = entry.get("matches") or []
    status = entry.get("status")
    if not matches: return None
    if status == "exact": return matches[0]
    if status != "ambiguous": return None
    name = (item_e or "").lower()
    cands = []
    if "(movie)" in name or "s&q" in name or "movie:" in name:
        cands = [m for m in matches if "movie" in m.lower()]
    elif "(still image)" in name:
        cands = [m for m in matches if "stl" in m.lower() or "still" in m.lower()]
    return cands[0] if cands else matches[0]

def build(base=None):
    base = Path(base) if base else Path(__file__).resolve().parent
    cat = base / "catalog"
    schema = json.loads((cat / "settings_schema.json").read_text(encoding="utf-8"))
    links = json.loads((cat / "menu_links.json").read_text(encoding="utf-8"))
    groups = json.loads((cat / "cat_groups.json").read_text(encoding="utf-8"))
    settings = {s["key"]: s for s in schema}
    linkmap = {}
    for e in links:
        path = e.get("path") or []
        if not path: continue
        k = (path[0], e.get("en"))
        linkmap.setdefault(k, e)
    counts = {"exact": 0, "ambiguous": 0, "skipped_leaf": 0, "none": 0}
    L, g_of, unlinked = {}, {}, []
    for gi, group in enumerate(groups):
        for ii, item in enumerate(group.get("items") or []):
            entry = linkmap.get((group.get("e"), item.get("e")))
            if not entry:
                counts["none"] += 1; unlinked.append(f"{gi}.{ii}"); continue
            match = pick_match(entry, item.get("e"))
            if not match:
                counts["none"] += 1; unlinked.append(f"{gi}.{ii}"); continue
            setting = settings.get(match)
            opts = (setting or {}).get("options") or []
            if not setting or len(opts) < 2:
                counts["skipped_leaf"] += 1; unlinked.append(f"{gi}.{ii}"); continue
            counts["exact" if entry.get("status") == "exact" else "ambiguous"] += 1
            L[f"{gi}.{ii}"] = match
            g_of.setdefault(match, gi)
    s = {}
    for key in list(dict.fromkeys(L.values())) + [k for k in CURATED if k not in L.values()]:
        setting = settings.get(key)
        opts = (setting or {}).get("options") or []
        if not setting or len(opts) < 2: continue
        label = setting.get("label") or {}
        en, zh = clean(label.get("en")), clean(label.get("zh"))
        z, e = zh or en, en or zh
        o = []
        for opt in opts:
            ol = opt.get("label") or {}
            oe, oz = clean(ol.get("en")), clean(ol.get("zh"))
            if not oe and not oz: continue
            o.append([opt["n"], oz or oe, oe or oz])
        s[key] = {"i": setting.get("id"), "z": z, "e": e, "s": SHORT.get(key, z[:8]), "g": g_of.get(key, -1), "o": o}
    s = {k: v for k, v in s.items() if len(v["o"]) >= 2}  # options without any label text are internal variants; a setting needs two real ones
    L = {k: key for k, key in L.items() if key in s}
    Q = [k for k in CURATED if k in s]
    D = {}
    for key, v in s.items():
        opts = settings[key].get("options") or []
        text = DEMO.get(key)
        n = None
        if text is not None:
            t = text.lower()
            for o in opts:
                ol = o.get("label") or {}
                if t in clean(ol.get("en")).lower(): n = o["n"]; break
        kept = [o[0] for o in v["o"]]
        D[key] = n if (n is not None and n in kept) else (kept[0] if kept else (opts[0]["n"] if opts else None))
    data = {"S": s, "L": L, "Q": Q, "D": D, "R": [k for k in REAL if k in s]}
    out_json = base / "v5_data.json"
    out_json.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    kb = out_json.stat().st_size / 1024
    unlinked_lines = unlinked[:80] + ([f"... {len(unlinked) - 80} more"] if len(unlinked) > 80 else [])
    report = [
        f"links exact: {counts['exact']}",
        f"links ambiguous resolved: {counts['ambiguous']}",
        f"links skipped leaf: {counts['skipped_leaf']}",
        f"links none: {counts['none']}",
        f"settings in S: {len(s)}",
        "curated resolved: " + (", ".join(k for k in CURATED if k in s) or "(none)"),
        "curated unresolved: " + (", ".join(k for k in CURATED if k not in s) or "(none)"),
        f"total options: {sum(len(v['o']) for v in s.values())}",
        f"JSON size KB: {kb:.1f}",
        "unlinked items (gi.ii):",
    ] + unlinked_lines
    (base / "v5_data_report.txt").write_text("\n".join(report) + "\n", encoding="utf-8")
    return data

def main(argv=None):
    argv = sys.argv if argv is None else argv
    build(argv[1] if len(argv) > 1 else None)

if __name__ == "__main__":
    main()
