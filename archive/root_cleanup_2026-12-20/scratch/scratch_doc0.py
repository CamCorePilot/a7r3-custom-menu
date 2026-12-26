# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
old_start = d.find('## 0. 一句话现状')
old_end = d.find('---', old_start)
assert old_start > 0 and old_end > old_start
new = """## 0. 一句话现状（2026-12-09 00:30 更新）

**持久化问题已解决**，且 **v7 模块的常驻 View 已在真机屏幕上渲染出来过**（用户肉眼确认看到「SD 快门音」设置页）。
现在剩下的两件事（都在应用层，不再是平台/引导层）：

1. **v7 主菜单页还没实现成常驻 View**：当前常驻 View 的内容是 `page_control.c` 的「快门音 EXT 页」；
   左轨 7 项 + 12 格快捷的 v7 主菜单只有 `v7_screen.c` 的渲染代码（原本给覆盖层探针用）。
2. **开机自动接管原厂 MENU 仍未稳**：host 用 `libproBC` 诊断触发时可靠（页面能弹、`live=1/opens=1/active=1`），
   但放在模块定时器里做就不可靠（注册表链表在某些时刻读到的是空表；更激进的每 tick 版本会让相机掉出 USB）。
   详见 §3d / §3e。

相机当前：原厂 UI 正常、`libIMDB.so` 是我们扩展件（冷启动后持久）、v7 模块常驻但**不接管**原厂菜单；
两个回滚源都在（`/usr/lib/libIMDB.a7r-factory.so`）。

---
"""
d = d[:old_start] + new + d[old_end + 3:]
open(p, 'w', encoding='utf-8').write(d)
print('handoff section 0 refreshed')
