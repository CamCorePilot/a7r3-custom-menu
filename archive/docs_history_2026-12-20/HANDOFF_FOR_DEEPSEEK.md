# 移交说明（给 DeepSeek）— Sony A7R III 菜单替换项目

写于 2026-12-07 深夜，由 Claude 在额度耗尽前编写。**先读本文，再读 `HANDOFF_FOR_CLAUDE.md`（原始项目交接，含全部防砖红线）。** 用户用中文交流，回答用中文，简短直接。

---

## 0. 一句话现状

目标：把 Sony A7R III（ILCE-7RM3，固件 3.10，区域 CX62001_CN2）的原厂菜单整套替换成原创 640×480 新菜单（哈苏式黑底克制 + 日系"硬核"信息密度），新功能融入对应分类，另有 12 格可自定义快捷设置屏。

**已完成：**
1. 设计：HTML 原型 v1→v5（v5 已接入相机固件里解码出的真实设置表）。
2. 相机直连通道：自写 Python 工具（WinUSB），官方 `serviceshell` 交互界面在这台机器上无法使用。
3. 在机转储：从运行中的 `im.elf` 读出 `CautionConfig.so` 的 `.bss`（菜单设置节点树），已验证、已离线解码。
4. 设置表：456 个设置、2069 个选项，中英日文名都解出来了；官方说明书 207 个菜单项里 185 个精确对应。

**未完成（按建议顺序）：** 读相机当前设置值 → 只读场景转储（原厂控件/图层）→ 验证"按编号打开任意原厂页面"（S1b）→ 验证"内存里改配色"（S1c）→ 原生实现（S2）→ 持久化（S3，最后做）。

相机当前状态：正常 USB 大容量存储模式，驱动已还原，没有任何守护进程在跑，没有任何持久写入。

---

## 1. 用户与协作规则（必须遵守）

- 语言：中文。回答先结论，少废话。用户非常在意 **token/额度**：不要大段重复、不要派一堆子代理、不要重做已完成的工作。
- 网页查资料用用户的 `ego-browser`（命令行浏览器扩展），不用别的浏览器抓取。
- 做 HTML 原型时：**渲染整页检查**（不只看屏幕区），CSS 类名必须唯一（曾因 `.sp` 类名冲突导致整页错乱）。
- 用户的电脑**自动提权**（没有 UAC 弹窗）；终端里的"危险确认"（输入型号名 `ILCE-7RM3`）**必须由用户本人输入**，任何脚本都不得代输，也不得用 `--yes` 绕过。
- 任何会改变相机的动作先说清楚再做；先离线 → 再 RAM-only 实机 → 最后才持久化。

### 项目红线（摘自 HANDOFF_FOR_CLAUDE.md，务必读原文）
- 不盲刷主力相机；不修改磁盘上的原厂可执行代码/内核（uImage/vmlinux.bin、av-cam.bin、im.elf、libObj.so、viewUnified*.so）。
- 所有 Zig 编译的 .so 必须 `DT_RELCOUNT=0`；写 `/usr` 必须用 `link()` 保证 `nlink>=1`。
- 绝不硬编码 SD 卡盘符；硬件 3D LUT / 色彩改动必须在关机前自动复位；兼容冷启动（早期 `LO_INACT`）。
- 服务模式里**禁止** `bk w`、`bk patch`、`bk unlock`、`tweak`，以及向 `/tmp_bt` 以外路径 `push`。
- 相机上 `/tmp /etc /setting /system` 等都是 NAND 上的 vfat（持久），不要写。

---

## 2. 环境速查

- 系统：Windows 11；主要用 PowerShell 7 与 Git Bash；项目根 `C:\Claude document\a7r3_fw_v310`（旧路径 `C:\Antigravity document\...` 里还有一份旧副本，不要用）。
- Python：系统 Python 3.13（跑分析脚本）；项目 `.venv`（带 pyusb、pycryptodomex 等，跑 `tools/svc` 必须用它）。
- 交叉编译：`tools/zig`（Zig 0.17.1，目标 `arm-linux-musleabi`，cortex_a9）。
- `tools/pmca-reloaded/pmca-console.exe`（v1.18.2，Rust 版）；`tools/Sony-PMCA-RE`（原版 Python，作协议参考库）。
- 无头截图：`"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe" --headless=new --disable-gpu --window-size=700,540 --screenshot=out.png "file:///...#v=quick&shot=1"`；`#audit=1` 配合 `--dump-dom` 读页面自检结果。
- ego-browser 脚本模式：`ego-browser nodejs -e "await import('file:///...mjs')"`，脚本里 `const task = await taskSpace("名"); const page = task.page("p1"); ... await task.finish({keep:[]})`。注意：同一文档内改 hash 不会重载页面，测试时给 URL 加 `?t=时间戳`；该 page 对象没有 `page.on`。
- 记忆文件（Claude 专用，可当参考）：`%USERPROFILE%\.claude\projects\C--Claude-document-a7r3-fw-v310\memory\`。

---

## 3. 目录与文件地图（本次新增/关键）

```
HANDOFF_FOR_CLAUDE.md          原始项目交接（红线、旧进度）
HANDOFF_FOR_DEEPSEEK.md        本文
ui_prototype/
  a7r3_menu_prototype_v1..v5.html   原型；v5 是当前版本（~94 KB）
  build_v5.py                  由 v4 生成 v5 的"精确匹配补丁"脚本（改 v5 请改这里再重跑，不要手改 HTML）
  build_v5_data.py             生成 v5_data.json（8 个测试）；test_build_v5_data.py
  v5_data.json                 v5 内嵌数据：128 个真实设置/676 个选项/129 个菜单行已接通
  catalog/menu_catalog.json    官方说明书目录（6 个分类，206 项 + "使用 MENU 项目"）
  catalog/settings_schema.json 全部 456 个设置（编号、中英日名、选项）
  catalog/menu_links.json      207 个菜单项→设置的对应（185 exact / 13 ambiguous / 9 none）
  catalog/cat_groups.json      v4 的分类列表（供生成脚本用）
  tests/v5-interact.mjs, nav-test.mjs   ego-browser 交互测试脚本
tools/
  svc/                         相机直连工具（第 4 节）
  menu/                        节点树解码与标签链接（第 5 节）
  diag/                        卡死进程快照分析、控制台探针（调试 serviceshell 时用，一般用不到）
dumps/s1/                      在机转储结果（b0/b1/b2.bin、bss_live.bin、node_objects.json、md.elf、日志）
build/menu-dump/               转储工具 md.elf 及 r.sh/c.sh
src/a7r3-native-ui/            已有的原生视图框架（README.md 很值得读）
  scene-inspector/menu-bss-dump.c   本次写的只读转储源码
```

---

## 4. 相机直连通道（`tools/svc`）

### 4.1 背景
官方 `pmca-console serviceshell` 能进服务模式并显示 `senser>` 提示符，但**不响应任何命令**（终端页、管道、中英文都试过；内存快照显示主线程在 `WaitForSingleObject`、一个线程在 `ReadFile`、无待处理 USB I/O）。**不要再试它。** 另外 `pmca-console driver bind/unbind` 必须在已提权的进程里运行。

### 4.2 组成
`winusb_backend.py`（ctypes 调 WinUSB，给 `pmca.usb.sony` 的 senser 类用；USB3 下读缓冲按 1024 对齐，并处理"零长度包探测"）、`senser_session.py`（绑定驱动、注册表/PnP 查设备、认证、push/pull/终端 `run()`）、`svc_daemon.py`（读 `cmds.txt` 执行，写 `out.log`）、`send.ps1`（往 cmds.txt 追加一条并打印回复）、`relay.py`（早期管道中继，已不需要）、`test_offline.py`（11 个测试）。

### 4.3 使用流程
1. 相机开机、USB 连接设为"自动"、当前是大容量存储（`USB\VID_054C&PID_0BFF`）；先在相机上**按一次 MENU**（让 `CautionConfig.so` 被映射）。
2. 在**新终端**运行（用户本人输入 `ILCE-7RM3` 确认）：
   `.\.venv\Scripts\python.exe .\tools\svc\svc_daemon.py --mode msc --work .\dumps\s1`
   约 5 秒出现 `READY`。若相机已在服务模式（`PID_0336`）用 `--mode attach`。
3. 发命令（我用的是）：`powershell -File tools\svc\send.ps1 'hasp'`；动词：`hasp` | `term on|off|reset` | `sh <命令>`（受子串黑名单保护：`rm ` `mv ` `dd ` `mount` `umount` `reboot` `of=` `/tmp/` 等）| `sh! <命令>`（绕过黑名单，只用于确认安全的只读命令）| `push 本地 /tmp_bt/x` | `pull /tmp_bt/x 本地` | `status` | `quit` | `quit-leave`（退出服务模式）。
4. 结束：`quit-leave` 后在 Python 里调 `senser_session.unbind()`（提权运行 `pmca-console driver unbind`）把 Windows 的 USBSTOR 驱动还回来。
5. 日志在 `dumps/s1/out.log`；读日志时用共享读模式打开（否则被守护进程占用）。

### 4.4 相机事实与坑
- 进入服务模式后若 **约 1 分钟内没有主机会话接管**，相机自己退出服务模式并变成 `PID_0994`（充电/HID，需用户按电源唤醒）。所以 `from_msc` 要快（现在约 5 秒）。
- `/tmp_bt` **默认不是内存盘**（蓝牙功能开启才会挂载）；它只是只读 ext2 根分区里的空目录。要用就自己挂：`sh! mount -t tmpfs -o size=2m,mode=0755 tmpfs /tmp_bt`，用完 `sh cd /` 再 `sh! umount /tmp_bt`（终端 shell 的 `cd` 会保留，不先 `cd /` 会 busy）。
- BusyBox 没有 `id`、`df`、`md5sum`、`sha256sum`；校验用 `openssl dgst -sha256`（会有 openssl.cnf 警告，可忽略）。
- 终端写入必须 ≤16 字节一片、片间停 2 ms（工具已处理）；命令行总长限制 200 字符。
- 内存很紧：MemTotal 约 110 MB，MemFree 约 2 MB，Cached 约 44 MB。
- im.elf 的 pid 每次开机不同（那次是 158）；`CautionConfig.so` 的运行基址那次是 `0x15c8e000`。

---

## 5. 本次完成的在机与解码工作（S1）

### 6.1 在机转储
- 源码 `src/a7r3-native-ui/scene-inspector/menu-bss-dump.c`，产物 `build/menu-dump/md.elf`（SHA-256 `395d41c5e4d0581aa0dd3efc711d1840c8fb4acff5e6be4dc203e903aed50939`）。只读 `/proc/PID/mem`（`O_RDONLY`），先校验 boot_id、`im.elf` 与库的 SHA-256、库 inode，写入仅限 `/tmp_bt`（必须是 tmpfs，否则拒绝）。分 3 份（每份 243,672 字节 + 64 字节头）。
- 结果：`dumps/s1/b0..b2.bin`（相机端与电脑端 SHA-256 一致），合并为 `bss_live.bin`（VA `0x9ad010`，731,016 字节）。**相机上运行的 `im.elf` 与 `CautionConfig.so` 与离线解包固件哈希完全一致。**

### 6.2 节点结构（已验证）
每个节点 10 个小端 32 位字：`w0` 虚表；`w1` 子节点数组指针（静态数组，**文件里是 0，真实目标要靠重定位表 R_ARM_ABS32 解出**）；`w2` 子节点数；`w3` 指向 8 字节 holder `{属性表指针, 条目数}`，属性表每条 3 个字 `(属性号, 标志, 值)`；`w4` 所有者（Root* 的选项指向其设置节点，其他节点指向库外对象）；`w5` 种类（2=有选项，0=叶子）；`w7=w8` 设置编号（选项则是 1 起的序号）；`w9=2` 表示列表第一项。**这些是静态结构，不是实时值。**

### 6.3 标签规则（关键发现）
属性 `(0,0,v)` 且 `v>>24==2` ⇒ 文字 ID = `(v & 0xffffff) | 0x1e000000`，到 `share/app/string_<语言>.uxc` 取文字。字符串表格式：4 字节对齐记录 = `u32 小端 id`（高字节 0x1e）+ UTF-8 文本 + `\0` + 填充到 4 字节。文本里可能含私用区图标字符（U+E000–F8FF），做匹配前先剥离。

### 6.3.1 结果数字
456 个设置全有英文/日文名（中文 455）；2069 个选项（1918 有英文名，没名字的多是内部变体，如对焦区域 27 个选项里只有 5 个有名字）。示例：拍摄模式 id 0x27（8 项）、对焦模式 0x31（5）、对焦区域 0x30、测光 0x3f（5）、ISO 0x34（35）、白平衡 0xa2（17）、创意风格 0x10（91）、JPEG 质量 0x168（3）。

### 6.4 脚本与测试（`tools/menu`）
`dec_lib.py`（公共库）→ `build_nodes.py`（`nodes.json` 15,647 节点、`roots.json`）→ `link_labels.py`（`settings_schema.json`、`menu_links.json`）；`match_menu.py` 是按符号名模糊匹配的旧版（只对上 45 项，已被标签匹配取代，可忽略）。测试：`test_menu_decode.py`（5）、`test_link_labels.py`（10）。

---

## 6. 原型进度（`ui_prototype`）

- v1/v2：基础设计；v3：整套替换原型；v4：新功能融入原分类 + 12 格可自定义快捷屏 + 主菜单 8 磁贴；**v5：接入真实设置表**。
- v5 新增：`opt` 视图（原厂设置的真实选项列表，当前值打勾）；选择设置页分组（常用/新功能/6 个分类，左右键换组）；快捷屏默认用真实设置（DriveMode、FocusMode、FocusArea、WhiteBalance、ISOSensitivity、MeteringMode、StlImageRecordFormat、SilentShutter、StillSteadyShot、CreativeStyle + 新功能 lut、steps）。
- 检查：页面自检干净（无 <16px 文字、无 <46px 热区、对比度达标）；ego-browser 交互测试通过。
- **当前值仍是示意值。**设计规则（黑底、单一橙色仅用于光标/选中、白色实心方块=开、数字 Bahnschrift、文字≥16px、热区≥46px、无渐变/阴影/圆角/动画）见 v5 页面底部"设计规范"。
- 用户反馈："挺好的"。

---

## 7. 下一步建议（已向用户提出，等待其确认）

**第 1 项：再连一次相机（只读，约 40 分钟），做两件事**
1. **读真实当前值：** 线索——相机备份区条目 `0x20008` 是一张 "BIN!" 值表，4 字节小端的 `(值, 编号)` 对，编号 1..99；原始 `Backup.bin` 里编号 `0x30` 的值是 7。**还没验证编号是否等于设置编号。** 做法：在 `senser_session.py` 里增加**只读**的 `bkr <十六进制id>`（`SonySenserCamera.readBackup(id)`，注意现有测试 `test_no_forbidden_methods` 禁了 `readBackup`，需要改成只允许读、仍禁写/保存/删除）；读出 `0x20008` 后，请用户对照相机屏幕念出约 8 个设置的当前值（拍摄模式、对焦模式、对焦区域、白平衡、ISO、测光、JPEG 质量、防抖…）来验证"编号→选项序号"。成功后让 v5 显示这台相机的真实值。
2. **只读场景转储：** 编译并在机上运行 `src/a7r3-native-ui/scene-inspector/scene-current.c`（`make build-scene`，需要 Zig），分别在原厂菜单页、Fn 菜单、取景画面三个状态各转储一次，了解原厂 UI 用了哪些控件/图层——这决定新设计里的色块、细线、刻度、大号数字能不能原生绘制（现有原生框架只验证过"24pt UTF-8 文字行"）。

**第 2 项（S1b）：** 验证"用编号/名称打开任意原厂页面"。这是"整套替换"能否成立的门槛（新菜单只做外壳，设置页继续用原厂的）。参考 `src/a7r3-native-ui` README 与 `stock_open.cpp`（目前只验证过重入"提示音"页）。只改内存、断电还原；注意先弄清 RAM-only 加载自制 .so 的办法。
**第 3 项（S1c）：** 验证内存里改原厂配色表（`color_cmn.uxc` 28 个 RGBA，原厂橙 `#DD5500`）让未替换的原厂页面也统一配色。
**第 4 项（S2）：** 原生实现快捷设置屏/菜单壳（MENU 键入口、返回路径、原厂兜底）。**第 5 项（S3）：** 持久化——全部在 RAM-only 下跑稳之后，才走 `a7r3-boot-runtime`（`libIMDB.so` 扩展 + 60s 双槽 boot-guard + SD 卡根目录 `DISABLE_MODS` 应急文件）。

**Kill 判据：** 若"打开任意原厂页面"不可行 → 退回"新旧并存"；若 RAM 改色不可行 → 原厂页面保持原样。

---

## 8. 其它背景（避免重复劳动）

- **官方说明书目录**（`helpguide.sony.net/ilc/1710/v1/{en,zh-cn}`，`nav#menu`）：6 个分类共 206 项：Camera Settings1 73 / Camera Settings2 45 / Network 17 / Playback 20 / Setup 46 / My Menu 5。
- **UXC 资源**（`unpacked/.../nflasha15_unpacked/share/app`）：`color_cmn.uxc`（28 色）、`style_cmn.uxc`、`LayoutMaster_Menu.uxc`、`master_*.uxc`（二进制索引，无字符串）、193 个 `view*.uxc`、34 个 `string_*.uxc`、`area_check_data.dat`（魔数 `UXAC`，触控命中区 ID 表，ID 形如 `0x0204e0xx`）。
- **菜单树在代码里**：`CautionConfig.so` 导出 456 个 `cmnViewSettingNodeRoot*`，节点运行时在 `.bss` 构造（所以才要在机转储）。
- 研究代码里还有：`ViewMenu(0xAA)` 三级 SettingNode 树、`procid==0xa8`、`@VFFC` 路由（原子 CAS）、`mp_stock_open_caught`（页名+模式→原生事件，仅验证过 AudioSignals）。
- 更早的 macOS 研究用过 Python `a7r3-usb-senser`（USB3 下 516→1024 字节缓冲对齐、16B/2ms 节流终端），本工作区没有；`libsencore.so` 的 `ProductInfo (pfunc 0x10)` 会按命令高字节 dlopen `/usr/lib/libproNN.so`——但那要写 `/usr/lib`，属持久写入，慎用。
- 实验日记：`src/a7r3-experiment-diary/`（含 `/tmp_bt` 的历史用法、各次事故复盘）。

---

## 9. 接手后第一步建议

1. 读 `HANDOFF_FOR_CLAUDE.md` 红线；
2. `cd C:\Claude document\a7r3_fw_v310`，跑一遍测试确认环境完好：`.\.venv\Scripts\python.exe -m unittest discover -s tools\svc -p test_offline.py`、`python -m unittest discover -s tools\menu`、`python -m unittest discover -s ui_prototype -p test_build_v5_data.py`；
3. 向用户确认是否开始"第 1 项"，并按第 4.3 节的流程连相机；
4. 写代码任务按项目安全规则实施，并由执行者自行审查和验证。
