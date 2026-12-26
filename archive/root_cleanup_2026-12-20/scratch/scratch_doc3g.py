# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3g. 第七轮（2026-12-09 01:05）—— 原厂按键路径已逆清楚（输入是最后一块）

在 libObj.so 里定位到**按键派发**（`native_port.c` 里早就留了锚点 `input_dispatch = libObj+0x8305bd`，是 Thumb，真入口 0x8305bc）：

```
832a2a  ldr r3, [r7, #0x3c]        ; 事件 id
832a2c  and r3, r3, #0xff000000
832a30  cmp.w r3, #0x15000000      ; 只有 0x15xxxxxx 才是按键事件
832a34  beq 0x832a40
832a36  ...  bl 0x8314dc           ; 其它事件另一条路
832a40  mov r0, r4 / mov r1, r5
832a44  bl 0x8305bc                ; ← 按键派发
```

`0x8305bc` 的派发循环（r4=manager）：`count=[r4]`、表=`[r4+0x20]`（每项 16 字节），逐个对象调
`vtable+0x54(event)` 和 `vtable+0x64(...)`。也就是说：**按键走"处理器对象链"，不是走 View 的 main**。

这解释了之前的所有现象：
- 我们 View 的 `main` 只在建页/布局时被调用（124 次），按键时**一次都没有**；
- 我们抓到的 `last_event=0x1200b001` 是 0x1200 类事件（帧/定时之类），根本不是按键；
- scene 里 `hit_cycle=0`、hit/capture 链为空 —— View 里没有原厂 widget，所以不在派发链里；
- `lean_view.c` 里已经有 `pass_input()`（按键 id 是 `0x15xxxxxx` 时才返回 id，否则返回 `0x11012005` 放行），
  说明**框架本来就有这条输入回调**，只是我们的 View 没有被接进链里。

### 下一轮可执行的两条（按性价比）
1. **把我们的处理器对象插进 0x8305bc 的处理器链**：找到该 manager 实例（从调用点 0x832a44 的上文/全局表拿），
   在 `[manager+0x20]` 的表尾加一个对象，vtable 的 0x54 槽做按键处理（针对我们页面时 consume，否则转发/返回不消费）。
   这是最小改动路径，风险是布局/容量与 0x54/0x64 的返回语义要验证。
2. **给 View 装一个原厂可聚焦 widget**（ViewManager 的 hit/capture 链）：更正统，但要摸清 widget 类与布局 API，工作量大。

### 当前装机（未变）
`build/ui-start/liba7r_menu_product_v21.so`（sha1 `ad85c49e`）：开机自动接管 MENU、按 MENU 出我们的页面、
断电重开自动恢复；**按键尚未接通**，页面内容仍是快门音 EXT 页。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-7 notes')
