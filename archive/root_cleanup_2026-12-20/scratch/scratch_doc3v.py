# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3v. 第二十二轮（2026-12-09 18:30）—— 自愈已装、触摸钩子已装；v7 渲染在真机上不显示

### 昨晚的 PID_0994
不是崩溃：相机在服务模式下**自己睡了**（休眠时 USB bulk 端点消失、只剩 HID）。人工上电后一切正常。

### 已装上的自愈（重要）
- `/usr/lib/liba7r_menu_product_v21.so.good`：可回退的"好版本"；
- `/etc/profile`（备份 `/etc/profile.bak_a7r`）：开机 uptime<180s 时检查 `/tmp/a7r_menu_ok` 标记——
  有标记 = 上次开机健康（删标记、保留当前模块）；无标记 = 上次没起来（把 `.good` 用 `.new+mv` 覆盖回去）。
  模块在页面内容创建成功时用裸 syscall 写这个标记（`bootmark()`）。
  注意：当前 `.good` 与装机模块都是"v7 黑屏"版本，需要人工再部署一次好版本才能生效。

### 触摸钩子：装上了，链也对
- 关键修正：ViewSystem 走 **`dlsym("pViewManager")` → `*(pvm)` → `vm+0x14` → `vs` → `vs+0x14` 回调单元**；
  不能用我们模块里的 `view_manager_global`（那是另一个全局，`obj_base+0x12d4e28`；真正的 pViewManager 在 `obj_base+0x12d4c04`）。
- 装上后 `gfx.report.bytes`（钩子调用计数）会增长（实测 4 次），说明钩子在链上且被调用。
- 注意：`a7_gfx_prepare` 在每次页面打开时会把整个 `s.gfx` 清零，所以别把钩子诊断写进 `s.gfx.report`。

### MENU 节点会被原厂改回去 → 需要持续重打
- 开机时 `patches=1`（`start_mode` 里打了一次），但过一会儿只读检查就是 `draws=2`（节点已不是我们的），`calls=0`（MENU 按了也不进工厂）。
- 改成**常驻 tick 里每 8 拍（≈2 秒）重新 hijack**（`s.repatch`），实测节点保持 `draws=1`；
  之后用户按 MENU 确实进了我们的工厂（页面打开、黑屏）——说明按键路径通了。

### v7 渲染黑屏（当前未解）
- `v7s_create` 返回 1、`label_live=37`、6 个字体 id 有效（`0x1000809/0x100080a`）、layer 与 label 都有地址；
- 但屏幕全黑；"创建时先把 37 个 label 文本写好再 `layer_active(1)`"这个修法**无效**；
- 已知能显示的只有旧 `graphics.c` 路径（8 label、1 字体、顺序：先 allocate 8 个 label → record_ctor+font_ctor → font_create → record_id → font_dtor → layer_create → label_ctor/label_layer/label_position/label_size/label_font/label_text → layer_active(1)）。
  → 下一轮把 v7 布局**搬进 `graphics.c` 那套已验证的构造顺序**（40 label、6 字体，文本生成逻辑直接复用 v7_screen.c 的 strip_text/quick 字符串）。

### 一个副作用要注意
进入/离开服务模式时如果我们的页面还开着，会触发 `hold(56)` → `phase=5 (MP_STOPPED_PINNED)` + `error=56`，模块停摆（要冷启动）。
→ 以后**不要在页面开着的时候切服务模式/拔插 USB**。

### 当前装机
- 菜单模块 = `build/ui-v7ff`（94,564 B，v7 布局 + 黑屏 + 钩子 + 周期重打）；`.good` = `build/ui-v7b`（同黑屏）；
- 已验证能显示的版本在 `build/ui-start`（68,940 B，旧快门音页），单独部署即可恢复可见页面；
- owner `9f1fd6d9…`、触控 core `68f3fce6…`、清单 `baddc593…`、原厂 owner `.orig` 在位。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated: round 22 status and next plan')
