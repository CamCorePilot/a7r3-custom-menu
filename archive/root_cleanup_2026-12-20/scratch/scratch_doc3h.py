# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3h. 第八轮（2026-12-09 01:08）—— View 级输入钩子全部证伪，只剩输入管理器一条路

给 `lean_view.c` 的 `pass_input()` 加了记录（`report.action=id`，采样 80 秒 + 用户按 MENU/上/下/左/右/OK）：

```
页面已打开（calls=1 live=1 opens=1 active=1）
view.entry=1   view.main=124（和上次一样，建页时就被调完）   view.action=0（pass_input 一次都没被调用）
page.event_count=0
```

结论（三条都试过了，全部证伪）：
- `main` 只在建页/布局阶段被调，按键不再进来；
- `pass_input` / `identity_params` **从未被框架调用**（offered 恒为 0）；
- `last_event` 恒为 `0x1200b001`（0x1200 类，非按键）。

所以 View 侧没有任何可用的输入入口。唯一可行的是 §3g 那条：**在输入管理器（libObj+0x8305bc 的 r4）的处理器表里插我们自己的对象**。
定位管理器实例的办法（下一步从这里接着干）：
1. 该派发函数是某个"输入管理器方法"，调用点 `0x832a44` 所在函数的 `this`（r4）就是从全局表/单例取来的；
   从 `0x832a44` 往前反汇编到函数入口，找 `ldr rN,[pc,#x]` → 字面量池 → 全局地址（libObj 数据段），那就是管理器实例；
2. 管理器布局：`count=[mgr]`、表=`[mgr+0x20]`（每项 16 字节）；每项的 `0x83053c(entry)` 是"是否适用"，`0x83054a(entry)` 取对象；
   对象的 `vtable+0x54` 被调用成 `(fp, converted_event)`、`vtable+0x64` 被调用成 `(obj, raw_event)`；
3. 插入方式：在表尾追加一项（指向我们的 handler 对象）+ `count++`；handler 的 0x54/0x64 里判断"我们的页面是否 active"，
   是则处理按键（0x15xxxxxx，映射见 `options.c` 的 `key()`）并返回"已消费"，否则返回"未消费"放行给原厂。
   —— 语义（0x54/0x64 的返回值、是否影响后续派发）**必须先验证**，别一次性改死。

### 当前装机（稳定）
`build/ui-pin/liba7r_menu_product_v21.so`（sha256 `dc29d9f9…`，含 pass_input 记录，行为与 `ui-start` 相同）：
开机自动接管 MENU、按 MENU 出我们的页面、断电重开自动恢复；按键未通；页面内容仍是快门音 EXT 页。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-8 notes')
