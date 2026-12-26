# -*- coding: utf-8 -*-
"""v7 layout = v6 classification + the mod ("EXT") features inserted into their natural groups."""
import json
from pathlib import Path

import build_v6_layout  # writes v6_layout.json

HERE = Path(__file__).resolve().parent
LAY = json.loads((HERE / "v6_layout.json").read_text(encoding="utf-8"))
LAY["cats"] = [c for c in LAY["cats"] if c["name"] != "我的菜单"]  # v7 has no My Menu page

# key, group, name, subtitle, options (first = default)
EXT = [
    ("@lut", "拍摄", "画质", "硬件LUT色彩", "5×9×9 · 8-Bank · 关机复位", ["原厂", "暖调", "清冷", "自定义"]),
    ("@raw14", "拍摄", "画质", "长曝14-bit RAW", "B门强制 14-bit", ["关", "开"]),
    ("@dof", "拍摄", "驱动", "景深合成", "未接通 · 序列请手动拍", ["关", "5张", "10张", "15张", "20张"]),
    ("@shutter", "拍摄", "快门与稳定", "自定义快门音", "SD 卡音源 · 16 ms 同步", ["关", "胶片", "电子", "自定义"]),
    ("@hud", "拍摄", "显示", "取景HUD遮幅", "2.39:1 / 65:24 / 1:1", ["关", "2.39:1", "65:24", "1:1"]),
    ("@redview", "拍摄", "显示", "星空暗红滤镜", "低亮度 · 护眼", ["关", "开"]),
    ("@nobright", "拍摄", "显示", "解除自动降亮", "强光/录影时保持亮度", ["关", "开"]),
    ("@wifi5", "连接", "Wi-Fi", "Wi-Fi 5GHz 提速", "802.11ac · CH149/36", ["自动", "CH149", "CH36"]),
    ("@touch", "系统", "按键与Fn", "全界面触控", "菜单/Fn/滑条", ["关", "开"]),
    ("@pinch", "播放", "浏览", "回放捏合缩放", "JPEG / ARW", ["关", "开"]),
]

ext_by_key = {}
for key, cat, group, name, sub, opts in EXT:
    ext_by_key[key] = {"name": name, "sub": sub, "opts": opts, "cat": cat, "group": group}

for key, cat, group, name, sub, opts in EXT:
    for c in LAY["cats"]:
        if c["name"] != cat:
            continue
        for g in c["groups"]:
            if g["name"] == group:
                g["items"].append({"z": name, "key": key, "ext": True})
                break
        else:
            raise SystemExit("no group %s/%s for %s" % (cat, group, key))

(HERE / "v7_layout.json").write_text(json.dumps(LAY, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
(HERE / "v7_ext.json").write_text(json.dumps(ext_by_key, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

print("items:", sum(len(g["items"]) for c in LAY["cats"] for g in c["groups"]))
for c in LAY["cats"]:
    if c["groups"]:
        print(" %s: %d groups / %d items" % (c["name"], len(c["groups"]), sum(len(g["items"]) for g in c["groups"])))
