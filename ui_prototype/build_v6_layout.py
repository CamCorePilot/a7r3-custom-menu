# -*- coding: utf-8 -*-
"""Classify the 206 official menu items into the v6 information architecture.

Output: v6_layout.json
Item label = zh official name with the (still image)/(movie) suffix stripped; `key` is the linked
setting key (None for action leaves).  Rules are ordered and keyed on the *source* Sony tab first,
so a movie item can never be mistaken for a still item.
"""
import json, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
CAT = json.loads((HERE / "catalog/cat_groups.json").read_text(encoding="utf-8"))
LINKS = json.loads((HERE / "catalog/menu_links.json").read_text(encoding="utf-8"))
DATA = json.loads((HERE / "v5_data.json").read_text(encoding="utf-8"))
KNOWN = set(DATA["S"])

linkmap = {}
for e in LINKS:
    path = e.get("path") or []
    if path:
        linkmap.setdefault((path[0], e.get("en")), e)

def resolve(cat, en):
    e = linkmap.get((cat, en))
    if not e or not e.get("matches"):
        return None
    if e.get("status") == "exact":
        return e["matches"][0]
    if e.get("status") == "ambiguous":
        cands = e["matches"]
        low = en.lower()
        if "movie" in low or "s&q" in low:
            cands = [m for m in cands if "movie" in m.lower()] or cands
        elif "still image" in low:
            cands = [m for m in cands if m.startswith("Stl") or "still" in m.lower()] or cands
        return cands[0]
    return None

SUFFIX = re.compile(r"[（(]\s*(静止影像|动态影像|still image|movie)\s*[)）]\s*$")
def short(zh):
    s = SUFFIX.sub("", zh or "").strip()
    return s or (zh or "")

def hit(en, rx):
    return re.search(rx, en.lower()) is not None

# ordered (source tab filter, category, group, regex); source tab "*" = any
RULES = [
    # Camera Settings1: manual-assist before the generic focus rules
    ("Camera Settings1", "对焦", "手动辅助", r"focus magnif|initial focus mag|af in focus mag|mf assist|peaking"),
    ("Camera Settings1", "对焦", "人脸与眼部", r"face/eye|face registration|regist\. faces|face prty"),
    ("Camera Settings1", "对焦", "区域与跟踪", r"focus area|focus settings|swt\. v/h|center lock-on|af track sens|af area auto clear|disp\. cont\. af|phase detect|af area regist|del\. reg\. af"),
    ("Camera Settings1", "对焦", "对焦方式", r"focus mode|priority set in af|af w/ shutter|pre-af|eye-start af|aperture drive in af|af system|af illuminator|af micro adj"),
    # Camera Settings1: picture quality
    ("Camera Settings1", "拍摄", "画质", r"file format|raw file type|jpeg|aspect ratio|aps-c|color space|lens comp|creative style|picture effect|picture profile|d-range|auto hdr|long exposure nr|high iso nr"),
    # Camera Settings1: exposure
    ("Camera Settings1", "拍摄", "曝光", r"exposure comp|reset ev|iso|metering|spot metering|exposure step|exposure std|ael|flash|ev comp|white balance|priority set in awb"),
    # Camera Settings1: drive / memory
    ("Camera Settings1", "拍摄", "驱动", r"drive mode|bracket|pixel shift|intvl|recall|memory \(|select media|reg cust shoot|higher resolution"),
    ("Camera Settings1", "拍摄", "快门与稳定", r"silent|e-front|release w/o|steadyshot|clear image zoom|zoom setting|zoom ring|anti-flicker|cont\. shoot"),
    ("Camera Settings1", "拍摄", "显示", r"disp button|finder|zebra|grid|live view|auto review|exposure set\. guide"),
    # Camera Settings2: movie block
    ("Camera Settings2", "拍摄", "视频", r"movie: exposure mode|s&q motion|file format \(movie\)|record setting|s&q settings|proxy"),
    ("Camera Settings2", "拍摄", "视频", r"af drive speed|af track sens|auto slow shut|movie w/ shutter"),
    ("Camera Settings2", "拍摄", "视频", r"audio|wind noise|video light"),
    ("Camera Settings2", "拍摄", "视频", r"marker"),
    # Camera Settings2: display / operation / shutter
    ("Camera Settings2", "拍摄", "显示", r"disp button|finder|frame rate|zebra|grid|exposure set\. guide|live view|auto review"),
    ("Camera Settings2", "系统", "按键与Fn", r"custom key|function menu|dial|av/tv|movie button|lock operation|audio signals"),
    ("Camera Settings2", "拍摄", "快门与稳定", r"silent|e-front|release w/o|steadyshot|stop|zoom|anti-flicker|cont\. shoot|digital zoom"),
    # Setup
    ("Setup", "拍摄", "显示", r"monitor brightness|viewfinder bright|finder color temp|gamma disp|display quality"),
    ("Setup", "系统", "按键与Fn", r"touch|volume|audio signals"),
    ("Setup", "播放", "保护与删除", r"delete confirm"),
    ("Setup", "系统", "电源", r"pwr save|power save|pwr off temp"),
    ("Setup", "系统", "日期·区域", r"date/time|area setting|language|ntsc/pal|copyright"),
    ("Setup", "系统", "固件与重置", r"version|setting reset|reset|cleaning mode|demo mode"),
    ("Setup", "连接", "USB与遥控", r"usb|pc remote"),
    ("Setup", "拍摄", "视频输出", r"hdmi|4k output|tc/ub"),
    ("Setup", "系统", "存储卡", r"format|file number|file name|rec\. media|rec folder|folder|recover image db|media info"),
    ("*", "连接", "蓝牙", r"ir remote"),
    ("*", "系统", "按键与Fn", r"function ring|lens ring"),
    ("Camera Settings1", "拍摄", "曝光", r"exp\.comp|red eye|wireless flash|external flash"),
    ("Setup", "系统", "其他", r"."),
    # Network
    ("Network", "连接", "Wi-Fi", r"wi-fi|wps|access point|frequency band|airplane"),
    ("Network", "连接", "蓝牙", r"bluetooth|pairing|ir remote"),
    ("Network", "连接", "FTP与传输", r"ftp|snd to|send to|computer|smartphone|remote"),
    ("Network", "连接", "USB与遥控", r"usb"),
    ("Network", "连接", "其他", r"."),
    # Playback
    ("Playback", "播放", "浏览", r"enlarge|index|view mode|rotate|photo capture|display rotation|av/tv|copy|media|group|jump|cont\. pb"),
    ("Playback", "播放", "保护与删除", r"protect|delete"),
    ("Playback", "播放", "评级与筛选", r"rating|slide show"),
    ("Playback", "播放", "输出", r"print|transfer"),
    ("Playback", "播放", "其他", r"."),
]

def classify(src, en):
    for s, c, g, rx in RULES:
        if (s == "*" or s == src) and hit(en, rx):
            return c, g
    return "系统", "其他"

CATS = [
    ("拍摄", "曝光 · 驱动 · 画质", "cam"),
    ("对焦", "AF/MF · 区域 · 人脸", "af"),
    ("连接", "Wi-Fi · 蓝牙 · 传输", "wifi"),
    ("播放", "浏览 · 保护 · 输出", "play"),
    ("系统", "存储卡 · 时间 · 重置", "hex"),
    ("我的菜单", "自定义 5 项", "star"),
    ("快捷设置", "自定义 12 格", "grid"),
    ("原厂菜单", "兜底入口", "undo"),
]
GROUP_ORDER = {
    "拍摄": ["曝光", "驱动", "快门与稳定", "画质", "显示", "视频", "其他"],
    "对焦": ["对焦方式", "区域与跟踪", "人脸与眼部", "手动辅助", "其他"],
    "连接": ["Wi-Fi", "蓝牙", "FTP与传输", "USB与遥控", "其他"],
    "播放": ["浏览", "保护与删除", "评级与筛选", "输出", "其他"],
    "系统": ["按键与Fn", "存储卡", "日期·区域", "电源", "USB与遥控", "固件与重置", "其他"],
}
# 组顺序细化：拍摄下面先放画质/显示再放视频
GROUP_ORDER["拍摄"] = ["曝光", "驱动", "快门与稳定", "画质", "显示", "视频", "视频输出", "其他"]
GROUP_ORDER["系统"] = ["按键与Fn", "存储卡", "日期·区域", "电源", "固件与重置", "其他"]

buckets = {}
for c in CAT:
    if c.get("e") == "My Menu":  # management actions only; the view is built in build_v6.py
        continue
    for it in c.get("items") or []:
        key = resolve(c.get("e"), it.get("e"))
        if key not in KNOWN:  # linked but without a labelled option list in v5_data
            key = None
        nc, ng = classify(c.get("e"), it.get("e"))
        buckets.setdefault((nc, ng), []).append((short(it.get("z")), key))

cats = []
for name, sub, icon in CATS:
    if name == "我的菜单":
        cats.append({"id": name, "name": name, "sub": sub, "icon": icon, "special": "mymenu", "groups": []})
        continue
    if name == "快捷设置":
        cats.append({"id": name, "name": name, "sub": sub, "icon": icon, "special": "quick", "groups": []})
        continue
    if name == "原厂菜单":
        cats.append({"id": name, "name": name, "sub": sub, "icon": icon, "special": "stock", "groups": []})
        continue
    groups = []
    for g in GROUP_ORDER[name]:
        items = buckets.get((name, g), [])
        if items:
            groups.append({"name": g, "items": [{"z": z, "key": k} for z, k in items]})
    cats.append({"id": name, "name": name, "sub": sub, "icon": icon, "groups": groups})

out = {"cats": cats}
(HERE / "v6_layout.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

print("items:", sum(len(g["items"]) for c in cats for g in c["groups"]))
for c in cats:
    if not c["groups"]:
        print("%s: special %s" % (c["name"], c.get("special"))); continue
    print("%s: %d groups, %d items" % (c["name"], len(c["groups"]), sum(len(g["items"]) for g in c["groups"])))
    for g in c["groups"]:
        print("   %-8s %2d  %s" % (g["name"], len(g["items"]), ", ".join(i["z"] for i in g["items"][:5])))
