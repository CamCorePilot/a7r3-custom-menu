# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3r. 第十八轮（2026-12-09 03:59）—— **v7 主菜单页已接进常驻 View 并渲染**

### 做法（复用现成渲染器）
`v7_screen.c` 本来就实现了完整 v7 快捷页（标题 + 计数 + **7 项左轨** + **12 格** name/value + 3 行状态条 + footer，共 36 个 label / 6 个字型），
而且用的是和常驻模块完全相同的 `struct a7_gfx_api`。所以没有重写渲染，只做了接线：

1. `lean_view.c` 的 `entry()/exit_view()` 改成调用 `mp_view_content_open()/mp_view_content_close()`（在 `product.c` 里实现，内部 `v7s_create_caught/v7s_destroy_caught`），不再用 `a7_gfx_create`;
2. 页面 `draw()` 端口改成 `v7s_quick_caught(&s.v7, row)`；
3. `graphics_catch.cpp` 增加 `v7s_create/quick/destroy` 的 C++ 异常垫片；`v7_screen.h` 整个 API 包进 `extern "C"`；
4. 产品侧四个卸载安全守卫加上 `||s.v7.status`（v7 上下文活着时不允许卸载）。

### 实测
```
resident: phase=2 error=0 registry_added=1
after open(MENU 路径): calls=1 rej=0 live=1 opens=1 active=1 page.error=0 draws=2
```
`draws=2` 说明 `v7s_quick` 两次都成功（创建失败时 draw 直接返回 0，不会有 draws）。模块体积 68,940 → **93,092 B**（含 v7 数据表）。

### 待验证（需要人眼/手指）
1. 屏幕上是否是 v7 快捷页（黑底、7 项左轨、12 格中文）；
2. 触摸/按键能否移动选择（触控运行时已常驻，FFC 桥是把触摸翻成 `FFC_UP/DOWN/CENTER/BACK` 喂给页面）。

### 当前装机
菜单模块 = `build/ui-v7b/liba7r_menu_product_v21.so`（93,092 B，sha256 `567d9314…`）；owner/core/清单同 3p 节；原厂 owner `.orig` 在位。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated: v7 page wired')
