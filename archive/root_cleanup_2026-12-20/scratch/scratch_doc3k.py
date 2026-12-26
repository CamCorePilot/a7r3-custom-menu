# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3k. 第十一轮（2026-12-09 01:30）—— 社区调研结论 + 本机验证的 `/etc/ld.so.preload` 通道

### A. 本机实测：`/etc/ld.so.preload` 在本相机上有效（重大发现）
```
写入 /etc/ld.so.preload = /usr/lib/libz.so.1  →  新进程 maps 里 libz 出现 3 条
删除该文件                                    →  同一命令 0 条
```
即：glibc 的 preload 机制在这台相机上**生效**，会把任意 .so 预载进**包括 im.elf 在内的每个进程**；
而 `/etc` 就是 nflasha10 vfat（与 `/tmp` 同一个挂载），**可写、重启保留**。

意义：
1. 有一条**完全可逆、不写 /usr** 的注入通道（删一个文件即回滚），比现在改 `/usr/lib/libIMDB.so` 安全得多；
2. 注入时机在 **im.elf 启动的最早期**（UI 初始化之前）—— 正好是我们做输入钩子/抢注表节点想要的时机；
3. 在 preload 的构造函数里可以**直接改 GOT/PLT 或函数指针表**（此时还没有别的线程），比注册表手术容易得多。
风险：preload 对所有进程生效，坏 .so 会让相机起不来（届时 shell 也会被预载坏）。所以第一步必须是"零依赖、只写标记文件"的最小 .so，
验证开机正常后再加代码；且 `dumps/deploy/` 里必须留一份"如何去掉 preload 文件"的说明。

### B. 社区现状（同族机型上，这件事已经被别人做成产品了）
- **[PCIEARIA/A6400-Extra-Menu](https://github.com/PCIEARIA/A6400-Extra-Menu)**（α6400/α6100，100% 纯 RAM、拔卡回原厂）：
  **在 Sony 原生 MENU 里加出"第 7 个 Tab"**（原生菜单项/弹窗，所以**按键和触摸天然可用**），还做过 "MenuTouchFull v3.2 全菜单 + 1500 弹窗 + Fn 12 宫格"，
  社区已把 A7R4A 移植点亮。源码 `v5-tab7/`（`core_qemu.c` + 8 个 `.mod`）开源、Zig 可编译、带 QEMU/单测。
  他们的关键手法：`/etc/ld.so.preload` 由蓝牙子进程触发 → 从 SD 卡加载 `freekb.elf` → `.mod` 插件；`boot.guard` 双次开机熔断。
- **[waisiwei17/sony-a7c-open-plugin](https://github.com/waisiwei17/sony-a7c-open-plugin)**（α7C FW2.00）：同思路的成熟发行版（SD 卡脱机自启 + `.mod` + 全菜单触控 + 24 项 Unicorn 单测）。
- **[ivica00/bionz-x-research](https://github.com/ivica00/bionz-x-research)**：QEMU/Unicorn **离线仿真** BIONZ X 固件（13 机身 9 内核），可用于**不上机**验证 patch。
- **[ma1co/Sony-PMCA-RE](https://github.com/ma1co/Sony-PMCA-RE)** / [PMCADemo](https://github.com/ma1co/PMCADemo)：PMCA 安卓 app 路线；
  **但本机固件里没有 dalvik/app_process/zygote**（本轮实测扫描），PMCA app 路线对 A7R III 不可用（`com.sony.scalar` 只是共享代码残留）。
- 值得再看：[nolan2628/ZVE10-Plugin](https://github.com/nolan2628/ZVE10-Plugin)、[751K/sony-look-bridge](https://github.com/751K/sony-look-bridge)。

### C. 由此得到的路线调整（推荐）
1. **换注入通道**：改用 `/etc/ld.so.preload`（先最小 .so 验证），把现在的 /usr 改动作为备选/回滚；
2. **换菜单集成方式**：走社区验证过的"**在原生 MENU 里加自己的 Tab/页**"（键位免费可用），放弃"劫持 0xaa 注册表节点 + 自绘 View"这条（它能显示但没有输入链路）；
3. **输入**：用 preload 的早期时机，直接改输入派发（`0x8305bc`）或它的调用方函数指针，而不是往输入管理器表里插对象；
4. **离线迭代**：照 bionz-x-research / a7c 项目做一个 Unicorn harness，先在 PC 上验证再上机。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-11 research findings')
