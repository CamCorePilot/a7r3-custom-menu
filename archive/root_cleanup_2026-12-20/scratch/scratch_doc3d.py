# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3d. 第四轮（2026-12-09 00:22）—— 常驻 View 的真实身份 + 自动劫持难点

### 结论一：屏幕上那页是「快门音 EXT 页」，按设计如此
`mp_page`/`mp_options`/`mp_page_event`（page_control.c）实现的就是**快门音设置页**（行：关闭/自定义音效1-3/重新加载SD卡/相机提示音），
`draw()` → `a7_gfx_update(row,selected,state)` 画这一页。
**v7 主菜单（左轨 7 项 + 12 格快捷）目前只有 `v7_screen.c` 的渲染代码，还没有做成常驻 View** —— 所以「按 MENU 出 v7 主菜单」
还差"把主菜单页接到这个 View 的 draw/event"这一步（HANDOFF 原文第 30 行「正规 View 页面 ⏳ 未开始」说的就是它）。

### 结论二：从模块定时器里做注册表劫持不可靠
- 一次性延迟劫持（residency 后 ~40 tick≈10 s）：能走到快照（读到 `draws=2`＝节点不是我们的），但**没有生效**
  —— 大概率原厂 UI 之后重新注册了自己的 0xaa 节点把它盖回去。
- 周期性复查（每 ~10 s 重新 patch）：快照开始返回失败（`draws=0`），且节点仍不是我们的。
- 更早的"residency 时 + 每个 tick 都 patch"版本：**相机会直接掉出 USB**（人工恢复）。已废弃。
→ 结论：注册表链表的遍历/改写在 root 的定时器上下文里不可靠（可能被锁/被重注册打断）。下一轮应换时机：
  1) 在 **im.elf 的 UI 初始化之前**（startup-owner 的早期 Init / libIMDB 扩展最早期）把 0xaa 节点接管；
  2) 或者不碰注册表，改为**钩 stock open 函数/它的 GOT**（`ViewSettingMenuToInstance` 导出符号存在，但没人按名字导入 → 由名字解析调用，可考虑 GOT/PLT 钩）；
  3) 也确认一下 `mp_registry_add_caught(r,0xaa,...)` 为什么没覆盖（`count()`/`selected_count` 语义）。

### 当前装机状态（稳定）
`build/uifix/liba7r_menu_product_v21.so`（sha1 `6fc0afc1`）：
- 常驻 `phase=2 error=0`，原厂菜单完全不受影响（`calls=0 live=0`）；
- 只有 host 用 `libproBC` 发 `op=6`（诊断）时才会劫持 + 推一次开门事件 —— 这条路径已用肉眼验证能弹出我们的页面。

### 已确认可用/不可用的诊断通道
- `libproBC`（ProductInfo 0xBC10）op=2 查询、op=6 触发一次"劫持+开门"、op=5 触发只读归属检查（`page.draws`）。
- 注意 op=1 被 `commandBC10` 直接拒（只允许 2/5/6/7）；`mp_page_report` 字段偏移：`serial@+8 opens@+12 exits@+16 active@+20 draws@+40 error@+48`（相对 `mp_report.page@184`）。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-4 notes')
