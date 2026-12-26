# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3t. 第二十轮（2026-12-09 04:12）—— 合成按键无效；找到触摸回调链，可自挂

### 试过但无效
用 `a->event_ctor(ev,0x15010080,4,1)` + `navigation.push(event_manager,ev,1)` 往事件管理器推一个"下"键：
`view.main` 没涨、`last_event` 仍是 `0x1200b001` → **合成的按键不会送到我们的 View**（UI 的按键走焦点/widget 链，不是事件管理器的 dest=4）。

另外 `resident_route.c` 的 `mpr_install()` 只是**一次 CAS**：把原厂 ViewMenu 的 route 字面量指针改成 `"@VFFC"`
（`property+40`: `view2+0x62de38` → `route_literal`）。它确实 `installed=1`，但之前已证实 MENU 路径不消费这个属性 → 不是输入通道。

### 可用的触摸链（下轮按这个实现）
触控运行时用这条链找回调单元（`runtime_native.inc`）：
```
vm  = *(view_manager_global)      // 我们模块有同一个 s.a.view_manager_global
vs  = *(vm + 0x14)                // ViewSystem
ws  = *(vs + 8)
cell= vs + 0x14                   // 输入回调函数指针所在单元
```
运行时在安装前把 `*(cell)` 存成 `rt.original` 并在 detach 时恢复 —— 所以**如果我们比它先装**，它就会链到我们的钩子。
时序上有利：我们模块 ~2 s 常驻，触控运行时 ~30–60 s 才装。

事件侧（`native_raw_tp_abi.h`）：
- 事件 id 用 `a7_lean_api.event_id(event)` 取；原始触摸帧 id = **0x11013008**；
- 参数是 ParamBase type6 拷贝对象：`data_address` 在 param+0x10、`data_bytes` 在 +0x14（对触摸帧必须 24）；
- 24 字节事件结构：`+00 source(0x11013001)`, `+04 int16 y`, `+06 int16 x`, `+08 int32 state`（1/0x80000001=down/move，0/2/3/0x80000002=up/cancel）, `+10 uint16 flags`(低4位 contact), `+12 uint16 timestamp`(16ms 单位)；
- 判定：只在 `state==0` 的干净抬起算一次点击，坐标用按下时锁存的 (x,y)，和我们 v7 的 12 格/左轨几何做命中。

**风险**：钩子写错会让触摸失灵（拔电池可恢复）。实现要点：钩子里只做只读+纯计算，先链到原实现（`rt.original`），绝不在钩子里分配/抛异常；装之前把原指针存到我们自己的状态里，卸载时写回。

### 当前装机
菜单模块 = `build/ui-key`（93,268 B，含合成按键试验，行为同 v7b）；owner `9f1fd6d9…`；core `68f3fce6…`；清单 `baddc593…`；原厂 owner `.orig` 在位。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-20 notes')
