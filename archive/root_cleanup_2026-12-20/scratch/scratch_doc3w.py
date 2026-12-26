# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3w. 第二十三轮（2026-12-09 18:40）—— 黑屏原因修好（离线），待下次接线验证

### 为什么 v7 黑屏
`v7_screen.c` 有自己的一整套构造顺序（先建 6 个字体、再建 layer、label 的文本全在 `v7s_quick` 里后设），
而真机上**能显示**的只有旧 `graphics.c` 的那套顺序（先 allocate 全部 label → 再 record/font → 再 layer →
每个 label 立刻 ctor/layer/position/size/font/text → 最后 `layer_active(1)`）。先填首帧那个修法无效，
说明问题在构造顺序本身（大概率是字体/记录在 layer 之前创建的时机），不是文本时机。

### 已经做好的替代实现（离线构建通过）
把 v7 布局**搬进了 `graphics.c`**（保持那套已验证的构造顺序）：
- `graphics.h`：`A7_GFX_LABELS 8→40`，`records[6][2]/fontbuf[6][18]/font_ids[6]`（6 个字体：16/20/24 × 白/橙）；
- `graphics.c`：`a7_gfx_prepare` 原样保留；`a7_gfx_create` 按"40 label → 6 font → layer →
  label ctor/layer/position/size/font/text（37 个上屏、3 个离屏备用）→ layer_active(1)"；
  `a7_gfx_update` 填 v7 文本（标题/计数/7 项左轨/12 格 name+value/3 行状态条/footer，选中格用 20pt 橙字）；
  `a7_gfx_destroy` 按原顺序释放 40 label + 6 record + layer；
- `product.c`：内容创建/绘制/销毁改回 `a7_gfx_*`（`draw()` 用 `s.v7_selected` 当选中格），
  `bootmark()` 自愈标记、触摸钩子、周期重打菜单节点都保留。

产物：`build/ui-v7gfx/liba7r_menu_product_v21.so`（94,416 B，sha256 `960cd243…`）。

### 下次接上相机要做的三步
1. `python tools/a7r_replace_so.py liba7r_menu_product_v21.so build/ui-v7gfx/liba7r_menu_product_v21.so`
2. 冷启动 → 拔 USB → 按 MENU，看是否出来 v7 页（左轨 7 项 + 12 格中文）；若出来，把该文件同时写成
   `/usr/lib/liba7r_menu_product_v21.so.good`（promote，之后开机自愈就以它为准）；
3. 手指点格子 → 看 `page` 高亮是否跟着变（触摸钩子已装，命中逻辑在 `input_hook`，选中格写 `s.v7_selected`）。

### 当前装机（用户今天先用着）
菜单模块 = `build/ui-v7ff`（v7 布局但不显示，MENU 黑屏）；`.good` = `build/ui-v7b`（同样黑屏）；
owner/core/清单/原厂 owner `.orig` 不变；相机可正常拍照，只是 MENU 是黑页。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated: v7 renderer ported to proven path, build ready')
