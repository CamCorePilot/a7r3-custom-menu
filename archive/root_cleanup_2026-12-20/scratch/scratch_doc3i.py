# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3i. 第九轮（2026-12-09 01:14）—— 输入管理器的定位进展（还没拿到实例）

读回来的实测数据（只读，`libproBC` op=5）：

```
s.a.manager = 0x175515e8   [vm+0]=0x17551560(em)  [vm+4]=0x1ff4d508  [vm+16..28]=0
event manager em = 0x17551560   [em+0]=0x17551590  [em+4]=0x63ab7ed  [em+0x2c]=0x1d
```

两点结论：
- `[vm+0]` 就是 event manager（不是输入管理器）；`[em+0]` 指向 `em+0x30` 一带，说明这两个都是"外壳对象"，
  输入管理器的处理器表（`count=[mgr]`、表=`[mgr+0x20]`、每项 16B）**不在这两个对象的前 0x30 字节里**；
- 静态链：按键派发 `0x8305bc(r0=[r4], r1=event)` ← `0x8326c8(r0=this,…)` ← `0x82fadc` 里 `ldr r0,[r4]`，
  即管理器是"某个输入源对象"的字段 0。继续往上一层找调用者就能拿到那个输入源对象/全局单例。

### 下一轮直接从这里接（不用再猜）
1. 找 `0x82f6xx…0x82fadc` 这个函数的入口，看它的 `this`（r4）从哪来（大概率又是 `ldr rN,[pc,#x]` 字面量池 → 全局）；
2. 或者**运行时扫描**：在模块里遍历堆区，找 `[obj] ∈ 1..16` 且 `[obj+0x20]` 可读、且该表里的项指向 libObj 代码段的候选对象，
   把候选地址报出来（只读扫描，慢但安全，一次就能定位）；
3. 拿到实例后先**只读**验证：dump `count` 与表里每项的 `0x83053c(entry)`/`0x83054a(entry)` 结果，确认语义再插入。

### 当前装机（已回滚到干净版）
`build/ui-start/liba7r_menu_product_v21.so`（sha1 `ad85c49e`）：开机自动接管 MENU、按 MENU 出我们的页面、断电重开自动恢复；
按键未通；页面内容仍是快门音 EXT 页。所有实验痕迹构建（`ui-pin`/`ui-mgr`/`ui-vmd`）仅留在本地 `build/`。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-9 notes')
