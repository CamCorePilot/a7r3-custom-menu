# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3s. 第十九轮（2026-12-09 04:07）—— v7 页可渲染；FFC 触摸桥与 v7 布局不兼容（已定位契约）

### 本轮结果
1. owner 改成用 `dlopen(CORE_PATH, 2|0x100)`（RTLD_GLOBAL）加载触控 core，重封印清单后部署；`libproF9.so` 现在能进 im.elf maps（5 段），
   但 F910 op2 仍返回 `result=23`、报告段为空 → 侧车与运行时的绑定还没对上（运行时 dispatch 的返回码，需再查 `runtime_abi.h` 的 tr 码表）；
2. 冷启动后触控完成准备：`stage=5`、`entry_calls=698`、`known_core=1`、maps 7 段 —— **改菜单模块后会自动重新校验（~2 分钟/698 块），无需干预**；
3. v7 页在真机上正常渲染：`calls=1 rej=0 live=1 opens=1 active=1 draws=1..2`。

### FFC 触摸桥的实际契约（`ffc_projection.c: project()`，逐条读出来的）
桥只接受**"快门音页"那套几何**，与 v7 页不兼容：
- `report[2]==2`(phase)、`report[17]==1`(view_live)、`report[22]==0`、nonce 匹配；`page[20]=row<=5`、`page[21]<=4`、`page[22]<=1`；
- view 对象：`view[0]==vptr`、`view[15]==0`、`view[16]==obj_base+0x12054e0`、27 个方法指针 == mp_base+固定偏移；
- **graphics 必须是 `a7_gfx_context` 且 `n==8` 个 label**（每个 label 的 vptr == obj_base+0x11eab90、互不相同、`labels[0]==gfx[14]==report[135]`）；
- **6 个热区矩形必须精确等于** `left=48, right=592, top=112+i*48, bottom=160+i*48`；
- 注册表快照要求 `top_id==0xffc && top_index==24`、`ffc_count==2`（bank0+bank1 各一个 0xffc 槽）、slot 的 `vptr==object+0x44`、module/factory 字符串精确匹配。

而我们的 v7 页是 36 个 label、4×3 十二格、没有那 6 个矩形 → **桥会返回 FFC_BAD_LAYOUT**，触摸到不了 v7 页。

### 两条可行路径（下一轮二选一）
- **A. 改桥**：把 `ffc_projection.c`/`ffc_profile.h` 的几何与 label 数量/索引改成 v7 版（12 格 + 7 项左轨），touch core 重建 + 重封印清单（流程已全部自动化）；
- **B. 自己挂触摸**：我们的模块在 `ViewSystem+0x14` 回调链上再挂一层（读 `0x11013008` 的 24B 触摸帧：`source,x,y,state,flags`），驱动 v7 页，再原样转发给触控运行时的回调（链式，不破坏原厂对焦）。

### 当前装机
owner `9f1fd6d9…`（全局加载 + 放宽 gate）、触控 core `68f3fce6…`、清单 `baddc593…`、菜单模块 `build/ui-v7b`（93,092 B，v7 页）、原厂 owner `.orig` 在位。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-19 notes')
