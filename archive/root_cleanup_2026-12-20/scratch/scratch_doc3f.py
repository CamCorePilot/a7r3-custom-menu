# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3f. 第六轮（2026-12-09 01:00）—— **按 MENU 自动进我们的页面：成立**；输入还没接上

### 接管时机换对了：模块 start() 里一次性打补丁
把 `hijack_stock_menu(1)` 从"定时器里周期性"改成 **`start_mode()` 成功绑定后立刻做一次**（这是 UI 已就绪、注册表有 209 个节点的时刻）：

```
patches=1  selected_count=1  regcount=210  MENU 节点 ours=1（只读校验 op=5 → draws=1）
```

- **用户肉眼确认：不接电脑，直接按 MENU 就出现我们的页面**；
- 断电重开后复核：`phase=2 patches=1 节点 ours=1` —— 接管自动恢复；
- 页面创建链路仍然 `calls=1 rej=0 live=1 opens=1 active=1`。
- 旧的周期性/每 tick 版本已废弃（前者读到空注册表、后者会让相机掉 USB）；现在只在 start_mode 里做一次。

### 输入（按键）为什么没反应——已定位
把 `view.main` / `view.last_event` / `page.event_count` 接进采样后实测：

```
页面创建期间: view.main=124, last_event=0x1200b001, page.event_count=0
用户按上/下/左/右/OK 期间: 三个计数都不再增长（main 仍 124，无新事件）
```

结论：**原厂的输入分发根本没有把按键事件送到我们这个 View**。
scene 快照里 `hit_cycle=0`、`hit_chain=[]`、`capture_chain=[]` 也印证：我们的 View 在 stock WidgetServer 里没有可聚焦控件，
所以按键走的是原厂的 hit/capture 链，到不了我们这里（C3 能进原厂对焦页，正是因为那走的是原厂自己的控件）。
另外唯一抓到的事件 id `0x1200b001` 也**不是** `options.c` 假定的 `0x1501xxxx` 家族 —— 就算事件到了，映射也得重新标定。

### 下一轮：输入的两条路
1. **注册真正的 stock 控件**（在 libObj WidgetServer 里创建可聚焦 widget，让 hit/capture 链包含我们的 View）——
   工作量中等，但这是原厂正统做法，按键/触摸都能走通；
2. **钩原厂按键处理**（把我们的 View 挂到焦点链，或替换按键回调）——风险更高但更快。
拿到事件 id 之后，用 `options.c` 的 `key()` 标的（0x15010070/80/60/110/90/a0）要按真机 id 重标。

### 当前装机
`build/ui-start/liba7r_menu_product_v21.so`（sha1 `ad85c49e`）：常驻、开机自动接管 MENU、按 MENU 出我们的页面；
页面内容仍是"快门音 EXT 页"（v7 主菜单页尚未做成常驻 View）。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-6 notes')
