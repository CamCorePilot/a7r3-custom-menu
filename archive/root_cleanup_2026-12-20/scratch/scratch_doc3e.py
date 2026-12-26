# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3e. 第五轮（2026-12-09 00:29）—— 自动劫持为什么读不到原厂节点

在常驻 tick 里做周期性复查（每 10 tick ≈ 2.5 s）并把 `hijack_stock_menu()` 的中间量写进 `mp_page_report`：

```
draws=0   selected_count=0   registry_count=0   patches=0   walkfail=0
```

`a7_menu_take_snapshot(...,0xaa,...)` **返回成功**，但 `registry_count=0` —— 从我们定时器上下文看，链表现在是空的。
而在 host 触发路径里（`libproBC` 诊断 op=6 → 同一函数）它能读到 `selected_count=1` 并成功改写节点、随后页面能打开。
→ 说明：**注册表链表在开机后某个时刻会被重建/搬家**（我们持有的 `view_registry_singleton`/`view_manager_global` 常量地址
在部分时刻看到的链表是空的），因此"从我们的定时器里开机自动改节点"这条路时序上不可靠。

### 结论 / 下一轮方向
- 想在**没电脑辅助**的情况下按 MENU 进我们的页面，不要再依赖"周期性改注册表"这条时序。可选：
  1. 在 im.elf **UI 初始化之前**（startup-owner 早期 Init，甚至 libIMDB 扩展最早期）就把 0xaa 节点接管/或抢先注册我们自己的 0xaa 节点；
  2. 钩 stock open 的解析路径（`ViewSettingMenuToInstance` 是 viewUnified2 的导出符号、无人按名字导入 → 可在它的调用方 GOT/PLT 上做重定向）；
  3. 先搞清楚 `view_registry_singleton` 在什么时刻是"活的"（在 take()/registry_ours() 成功的时刻读一次，和空链表的时刻对比 `manager`/`registry` 字段）。
- 同时别忘了**功能面**还差：v7 主菜单（左轨 7 项 + 12 格快捷）还没实现成常驻 View（当前常驻 View = 快门音 EXT 页）。

### 当前装机（稳定，已复核）
`build/uifix/liba7r_menu_product_v21.so`（sha1 `6fc0afc1`）：常驻 `phase=2 error=0`；host 触发路径复核
`calls=1 rej=0 live=1 opens=1 active=1`（页面可弹）。原厂菜单不受影响。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-5 notes')
