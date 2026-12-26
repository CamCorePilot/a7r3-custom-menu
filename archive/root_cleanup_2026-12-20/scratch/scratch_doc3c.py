# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3c. 第三轮（2026-12-09 00:15）—— v7 页面已在真机屏幕上显示

### 破案：一个残留的无条件 return 0
之前给守卫打原因码时，替换文本在守卫块后面留下了一个孤立的 `{s.r.factory_rejected++;schedule();return 0;}`
—— 守卫通过（why=0）之后**必然**被拒，看起来像「过了守卫还失败」。删掉它之后：

```
calls=1  rej=0  live=1  obj=0x24e19050  vptr=0x24e19094  page.opens=1  page.active=1
scene: view_id=170 registry_top_id=170 module=/usr/lib/liba7r_menu_product_v21.so factory=A7ProductViewFactory21
```

**用户肉眼确认**：屏幕上出现了自制页面（内容：SD 快门音 / 关闭 / 自定义音效 1-3 / 重新加载 SD 卡 / 相机提示音 / 未知 | 正在检查SD）。
这是 v7 的 EXT（快门音）子页 —— 说明 View 渲染链路（libObj WidgetServer + 我们的 a7_gfx/a7_lean_view）在真机上成立。

### 另一个必要修正
`if(!a7_gfx_prepare(...)||!schedule())` 里的 `schedule()` **不能**作为建页前置条件：
真实开门路径不在我们自己的定时器里（`s.inside_timer==0`），`trylock(mutex)` 拿不到锁就返回 0 → 被拒。
改成 `gfx_prepare` 必须成功、`schedule()` 尽力而为（owner tick 会再排），建页即成功。

### 已知问题（下一轮要解决）
1. **开机自动劫持会挂**：把 `hijack_stock_menu()` 放进 residency + 每个 resident tick 之后，相机直接掉出 USB（需人工恢复）。
   当前**装的是安全版** `build/uifix`（sha1 `6fc0afc1`）：只在 host 用诊断 op=6 触发时才劫持 + 推开门事件，
   所以相机稳定、原厂菜单照旧。要自动化必须换更安全的时机（例如 residency 后延迟若干 tick 只 patch 一次）。
2. **打开后落在「SD 快门音」子页**，不是顶层 v7 菜单 —— 很可能 `a7_navigation_target(...,0xaa,19,...)` 的 mode=19
   被页控当成初始页/行（`menu-ui/page_control.c` / `navigation.c`）。
3. **MENU/方向键无响应**：scene 里 `hit_cycle=0`、hit/capture 链为空 → 我们 View 的输入分发没接上
   （`lean_view.c` 的 29 项 vtable / `page_control.c` 的事件路由）。
4. 离开后按 MENU 黑屏/卡住 —— 与 2/3 同源；UI 卡住时冷启动（image_drop + reboot）即可恢复。

### 复现路径（安全版）
1. 装 `build/uifix/liba7r_menu_product_v21.so`（safe rename，见 §5.2）；
2. 冷启动；用 `libproBC` 先读 nonce，再发 `op=6`（诊断）→ 模块劫持原厂 0xaa 节点并推一次开门事件；
3. `op=2` 查询：`factory_calls=1 / view_live=1 / page.opens=1 / page.active=1`；
4. `scene-current.elf` 确认 view 170 → 我们的 module/factory。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-3 results')
