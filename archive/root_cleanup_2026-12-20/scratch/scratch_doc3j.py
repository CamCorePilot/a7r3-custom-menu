# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3j. 第十轮（2026-12-09 01:23）—— 运行时内存扫描危险，已停用

试了"在模块里直接扫内存"来定位输入管理器：
- 在 event manager `0x17551560` ±64KB 范围内按 `[x]∈1..8 && [x+0x20] 可读 && 表首字指向代码段` 扫描；
- 结果：发给相机的 `op=5` 让 **UI 线程崩溃，相机 USB 卡在 PID_0336 不应答**，只能拔电池恢复。

**结论：以后不要再在相机进程里做裸指针内存扫描**（`s.a.reader` 有 8192 次读取预算，绕开它的裸读会 hit 未映射页）。
要继续找输入管理器，只能走静态反汇编（无运行时风险）：
1. `0x82fa3c`（输入源对象的 `handle(event)`，`this=[r4]`→管理器）的调用者；
2. `0x82fadc` 所在函数的 `this` 来源；
3. 或找 Sony 的输入源单例（`ldr rN,[pc,#x]` → 只读数据段里的全局指针）。

另外本轮把相机**恢复成干净构建**并复核：
```
/usr/lib/liba7r_menu_product_v21.so sha1 = ad85c49e…（ui-start）
phase=2 error=0 patches=1 calls=0 live=0
```
（`patches=1` 说明开机自动接管仍在生效，按 MENU 仍出我们的页面。）

### 操作纪律（新增）
- **不要在真机上跑裸内存扫描/遍历**；需要运行时信息时，只用 `s.a.reader`（带预算）或已知对象的小窗口。
- 每次实验前确认 `build/ui-start` 这个回滚构建在本地可用；动手后坏了就 deploy 回它。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-10 notes')
