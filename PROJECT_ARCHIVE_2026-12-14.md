# Sony A7R III (ILCE-7RM3) 固件改造项目完整档案

> 最后更新：2026-12-14
> 工作目录：`C:\Codex document\a7r3_fw_v310`
> 参与 AI：Claude（多轮）、DeepSeek、Qoder（本轮）

---

## 1. 项目概述

### 1.1 目标

对 Sony A7R III（ILCE-7RM3，固件 3.10，国行 CX62001_CN2）进行深度固件改造，**不刷机、不改原厂可执行代码**，通过运行时内存注入实现：

1. **全新原生菜单**（View 0xFFC，640×480，中文）
2. **硬件 3D LUT 色彩**（CamCore 5×9×9 = 405 点，8 bank，1620 字节）
3. **自定义快门音效**（SD 卡加载，16 ms 延迟）
4. **全界面触控 + 回放双指缩放**
5. **景深合成**（最终以 PC 端 PTP 全链路交付）
6. **持久化**（跨重启/拔电池保留）

### 1.2 机身信息（实机验证）

| 项目 | 值 |
|---|---|
| 型号 | ILCE-7RM3（非换屏版 7RM3A） |
| 产品代码 | 0032829325 |
| 序列号 | 05089816 |
| 区域 | CX62001_CN2（中国大陆） |
| 固件 | 3.10（原厂 3.00 升级而来） |
| SoC | CXD90045 BIONZ X |
| 镜头 | 0xa0c57e，固件 1.02 |
| USB PID | 大容量 0BFF / 服务 0336 / PC遥控 0C33 / 充电 0994 |

### 1.3 硬件限制（已确认不可突破）

- 4K 60fps 视频（IMX251 带宽 + 硬件编码器 IP 物理限制）
- 10-bit 4:2:2 内录/外录 RAW
- 突破 10 fps 连拍或扩大缓存
- 改善原生高 ISO 画质或重写 RTOS 相位对焦算法
- 卡槽 2 升级 UHS-II
- 重新签名官方加密 `.dat`/`.exe` 固件（FDAT 尾部 256 字节 RSA-2048 签名）

---

## 2. 硬件与固件架构

### 2.1 三核异构

| 核 | 系统 | 说明 |
|---|---|---|
| ARMv7 Cortex-A | Linux 3.0.27 + glibc 2.11.2 | 单进程 `/usr/bin/im.elf`，180+ 线程 |
| ARM/Thumb | RTOS `av-cam.bin` | 基址 0x635c6000，SHA256 `35e3ff3f…` |
| MIPS32 LE | 视频协处理器 `vcd_firmware.bin` | 基址 0x80000000，SHA256 `18b06ba8…` |

### 2.2 关键原厂库

| 库 | 作用 | SHA256 |
|---|---|---|
| `im.elf` | 主进程 | `866729eb…` |
| `libIMDB.so` (31,468 B) | 模块注册表 | `0f4d6355…` |
| `libObj.so` | UI 框架核心 | `94ce6ec4…` |
| `viewUnified2.so` (10.75 MB) | 视图工厂 | `9b243bb9…` |
| `viewUnified3.so` | 回放缩放视图 | — |
| `viewUnified4.so` (2.75 MB) | 触控相关（实际未映射） | `24e6a063…` |
| `CautionConfig.so` | 菜单设置节点树（456 设置） | — |
| `libMWF.so` | 对象消息总线 | — |
| `libsencore.so` | 插件入口 `ProductInfo` | — |
| `ld-2.11.2.so` | 动态链接器（有 DT_RELCOUNT bug） | `7c215cee…` |

### 2.3 关键地址

| 用途 | 地址 |
|---|---|
| LUT 实例基址 | `0xF3000000` / `0xF3100000` |
| LUT 门控寄存器 | `base+0x15d40` |
| LUT 8 bank | `base+0x17000`…`0x17800` |
| LUT 置换表 | `av-cam.bin` VA `0x63e5e16e` |
| `LutBuildOrCopy` | `0x63ac7d8a` |
| `CamCoreLutUpdate` | `0x63bcf92c` |
| ViewManager 全局 | `libObj+0x12d4c04` |
| ViewSystem 回调桥 | `ViewSystem+0x14` |
| 触控事件 | `0x11013008` / `0x11013001` |
| 快门曝光开始 | `libObj+0xa363c9` (cat=0x200a, msg=0x1026) |
| GOT 槽（ObjPin::Send） | `libObj+0x121b604` |
| 创意风格枚举转换 | `libObj+0xa7d184`（接受 0x16d..0x17b） |
| RTOS 命令 | `0x4039`（风格）/ `0x40f0`（Gamma）/ `0x40c8`（双范围色彩） |
| 菜单路由 | `ViewMenu 0xAA`，`procid==0xa8`，`@VFFC` 原子 CAS |
| 缩放事件 | `0x130d3003`（缩小）/ `0x130d3004`（放大） |
| 固件放大器分发 | `libObj+0x8326c9` |
| 4K60 矩阵 | `0x63f79232`（字节 `0x63f7924b`） |
| 编码器资源表 | `0x63e24ed0`（148×100B）/ `0x63e29854`（168×40B） |
| IMX251 传感器 | `0x641fe1c0`（vtable `0x64692730`） |
| 时序覆盖槽 | `0x6402f4e0` / `0x6402f4e8` |
| VCD 总线 | `0xf4001000` / 请求 `0xf4001004` |
| GIC EOI | `0xf8000110` |

---

## 3. 分区布局

| 设备 | 挂载点 | 类型 | 大小 | 说明 |
|---|---|---|---|---|
| nflasha1 | — | vfat | 8 MB | vmlinux.bin + initrd.img |
| nflasha2 | `/setting` | vfat **sync** | 20 MB | Backup.bin、ulogio.bin、LUT 文件 |
| nflasha3 | `/system` | vfat | 48 MB | 内核 + RTOS |
| nflasha5 | `/wbi` | WBI1 | 60 MB | 休眠快照（643 段） |
| nflasha7 | `/rootfs` | ext2 | 8 MB | libc、busybox |
| nflasha10 | `/tmp` = `/etc` | vfat **sync** | 12 MB | 持久！boot marker、trace |
| nflasha11 | `/log` | vfat | 500 MB | — |
| nflasha12 | `/cert` | vfat | 40 MB | — |
| nflasha15 | `/usr` | ext2 **ro** | 300 MB | im.elf、libIMDB.so 等 |
| nflasha18 | `/lens` | vfat | 20 MB | — |
| nflasha23 | 动态 `B:` | FAT12 | 2 MB | 嵌套 MBR |

**关键认知**：`/tmp` 和 `/setting` 都是 **sync 挂载的 vfat**（不是 tmpfs），文件跨重启、跨拔电池保留。`/usr` 是 ext2（无日志），**rw 状态下拔电池会撕裂文件系统**。

---

## 4. 工具链与环境

### 4.1 编译

- **Zig 0.17.1**（`tools/zig/`），目标 `arm-linux-musleabi`，cortex_a9
- **强制规则**：`DT_RELCOUNT=0`（否则 `ld-2.11.2.so` 首次 PLT 调用 SIGSEGV）；禁止隐式全局构造函数；无 RWX 段
- **zig 0.17.1 已知 miscompile**：链式三元返回 const 指针、assert 内位运算、同一表达式内重复加载 const 数组元素 → 先加载到局部变量，用 if/else 代替三元链
- ARM 目标**无 libc 头文件**（`<string.h>` 不可用）→ 逐字节比较字符串
- 构建脚本用 GBK 解码编译器输出 → 中文错误信息会杀死读线程 → 必须 `PYTHONUTF8=1`
- 源码是 **UTF-8**（相机渲染 UTF-8），不是 GBK（硬 = `E7 A1 AC`）

### 4.2 相机服务模式（svc）

- `tools/svc/svc_daemon.py --mode msc|attach`
- `tools/svc/svc_auto.py`（`start_daemon` / `kill_stale_daemons` / `send`）
- `tools/svc/senser_session.py`（`Senser.from_msc()` 切换 MSC→服务模式）
- `tools/svc/pull_trace.py`（**最可靠的 trace 拉取方式**）
- **svc `sh!` 命令行上限 200 字符**；首 token 是动词，必须带 `sh! ` 前缀
- **相机 busybox 极度精简**：无 head/xxd/od/awk/base64/hexdump/wc；`printf '\x03\x00'` 被 svc_auto 拒绝（非 ASCII）
- **写二进制文件**：本地 Python 生成 → `push "<绝对路径>" /tmp_bt/NAME` → `sh! rm -f TARGET && cp /tmp_bt/NAME TARGET && sync` → `busybox sha1sum` 验证
- **push 相对路径解析到 `dumps/s1/`** → 必须用绝对路径
- **pull 绝对远程路径需要 `MSYS_NO_PATHCONV=1`**（Git Bash）
- 服务模式与 Wi-Fi 远程**互斥**；服务模式启动**不加载菜单模块**（boot hook 不跑）
- 残留 `svc_daemon.py` 进程争抢 USB → 每次 send 挂起 → `kill_stale_daemons()` 解决

### 4.3 QEMU 模拟器

- Fork：`/home/a7r3/sony-a6400-qemu-11.1.3`（WSL 用户 `a7r3`）
- 启动：`tools/emu/try_build.sh NAME BUILD_DIR keys…`
- **陷阱**：recipe 用**第二个 `-M liveview-source=bars`** 开启 liveview（run.out 里看不到）
- CAMPIG（`cxd90045_cam.c`）拥有 LUT 寄存器；可见色带是 guest 合成的色度渐变，经 VPH（`cxd90014_vph.c` `vph_compose`）显示
- **opt-in LUT 显示**：`A7R3_LUT_VIEW=1` 环境变量
- **resume（loadvm）运行不回显 guest trace** → 必须用 snapcold serial
- 模拟器 **pm 写入无效**（焦点步进/间隔拍摄写不进去）→ 写语义探针必须上真机

### 4.4 备份

| 路径 | 大小 | 说明 |
|---|---|---|
| `dumps/usr_img.img` | 209,716,224 B | /usr 原始镜像 |
| `dumps/usr_img_try.img` | 209,716,224 B | 第一次修复后 |
| `dumps/usr_img_fresh.img` | 209,716,224 B | 第二次拉取（200/200 unique） |
| `dumps/backup_nand/*.img` | 574,554,112 B | 12 分区全量备份 |
| `backups/Backup_ILCE7RM3_v310_orig.bin` | 1,277,738 B | 原厂设置备份 |

---

## 5. 项目时间线

### 5.1 第一阶段：实验日记（2026-10-20 → 11-06，18 天，Claude）

| 日期 | 里程碑 |
|---|---|
| 10-20 | USB 服务连接（0x0336）；1.96 GB 逻辑闪存获取；固件解包；16 分区切片 |
| 10-21 | AudioIP 编解码器逆向（SNR 57.34 dB）；**DT_RELCOUNT 崩溃**发现；QEMU 沙箱；USB3 对齐修复 |
| 10-28 | 服务门控加固；live canary 验收；SD 音频资产契约 |
| 10-29 | libsencore 进程内入口；5 个子系统原型；libIMDB 184→185 纯数据扩展；CA10 断连 |
| 10-30 | WBI1 缓存清除；**nlink≥1 原子替换**；v5 受保护重启 ACCEPTED；v6-v8 物理电源开关黑屏 ×3 |
| 10-31 | v9 电源域恢复；**v13 16ms 延迟**；v14 三槽菜单；4K60 Phase 1-11 |
| 11-01 | Phase 12a-12h；冷唤醒 0x102 死锁；**拔电池 LO_INACT error 34**；触控 V1-V7 |
| 11-02 | 触控 V8-V12（5px 标签重叠修复；SD 动态盘符） |
| 11-03 | 触控 V12-V14 |
| 11-04 | 触控 V14r2/V15/V16（RAW m_contType=15） |
| 11-05 | 单次重试 guard；**V16 双指缩放首次真机成功**；V17 部署 |
| 11-06 | V17 冻结；FL2/FL3 LUT 离线编解码验证 |

### 5.2 第二阶段：部署与菜单（2026-12-07 → 12-09，Claude + DeepSeek）

| 日期 | 里程碑 |
|---|---|
| 12-07 | 固件完整解包；服务模式自动化；Backup.bin 备份；3 个永久 tweak；Zig 工具链；菜单 HTML 原型 |
| 12-08 | 12 分区全量备份；boot-runtime 离线构建；"重启后回退"误诊；v7 页面黑屏 |
| 12-08 22:50→12-09 04:20 | 21 轮迭代：注册节点改名突破 → 页面显示 → 自动接管 → 键分发逆向 → 触控链找到 → PID_0994 |
| 12-09 | 自愈安装；触控 hook 正确安装；v7 黑屏根因修复 → `ui-v7gfx`/`ui-v7gfx2` |

### 5.3 第三阶段：LUT 与菜单接线（2026-12-11 → 12-14，Claude + Qoder）

| 日期 | 里程碑 |
|---|---|
| 12-11 | S0b 模拟器验证（0/405 词差异）；opt-in LUT 显示补丁；**真机暖调验证**（照片 R−G +5.3 / G−B +6.3） |
| 12-12 | 菜单接线（原厂/暖调/清冷）；3 个拍照 bug 修复；自定义 .cube USB 直推；扫描线 → chroma-only 默认；DOF 探针 v1-v17 全失败；**/usr 修复**（50 块）；netlog fork 导致服务模式挂起；`.new+mv` 部署验证 |
| 12-13 | MWF 探针最终 rc=4 → 机内放弃；**PC USB-PTP 包围打通**（镜头动了；步进映射 1/2/3/4-6/7）；USB3"障碍"撤回（是初始化顺序 bug）；**官方 PTP2 自动下载交付**（5+9 帧验收）；拔电池持久化实现 |
| 12-14 | 持久化验证；/usr 二次修复（14 块，free 6804→7714）；菜单优化 13/14；扫描线修复（LB_FB_US=3s）；双 LUT 槽；**O_TRUNC 修复部署（91a8826d）**；opt 重写为 `\x03\x00`；**lutboot trace 验证通过** |

---

## 6. 各模块详细情况

### 6.1 常驻底座与自愈（a7r3-boot-runtime）

**原理**：向 `/usr/lib/libIMDB.so` 追加**纯数据 PT_LOAD 描述符**（module_id=0xfffe, group=6），184→185 条，原厂代码段零字节修改。主进程 `im.elf` 通过原生生命周期回调拉起外部编译的协调模块。

**核心组件**：

| 组件 | 路径 | 大小 | SHA256 |
|---|---|---|---|
| 扩展 libIMDB | `/usr/lib/libIMDB.so` | 61,840 B | `f2620309…` |
| 启动守卫 | `/usr/bin/a7r-boot-guard-v21.elf` | 52,516 B | `eb661c3e…` |
| 启动协调器 | `/usr/lib/liba7r_startup_full_v14.so` | 79,028 B | `c68e7109…` |
| 退出桥 | `/usr/lib/liba7r_full_exit_bridge_v14.so` | 2,384 B | `41d3fbcc…` |
| 触控清单 | `/usr/lib/a7r_touch_boot_v1.bin` | 128 B | `ae34692d…` |

**双槽事务日志**：`/tmp/a7r-boot-guard/` 下 `state.a`/`state.b`，各 256 字节（magic `A7GXST01`，尾部 32 字节 SHA256），60 秒 READY 超时自动回滚原厂 libIMDB。

**V17 单次重试**：`retry_started()` 仅在两槽完整有效、`latest.phase==STARTED`、`previous.phase==ACCEPTED`、三个 boot_id 互不相同、无 failure 文件时允许一次重试。

**四个真机修复**：
1. `0xbd18` 分配后立即刷新 `/proc/self/maps`（error 11，堆增长）
2. `/dev/mem` 用 `pread64` 替代 `O_SYNC mmap2`（error 37，writecombine 缓存不一致）
3. 拔电池冷启动早期 `LO_INACT` 接管（error 34，`native_inact_act` 路径）
4. 外部 `A7TBM001` 签名清单 + 48 KiB 分块可选加载器（打破哈希环）

**红线**：
- 替换被映射文件前必须 `link()` 保留旧 inode（`nlink>=1`），否则 `/usr` 无法 remount ro（EBUSY）
- `/usr` 属主 `uid=57285, gid=1000, mode=0755`（不是 0:0）

### 6.2 自定义快门音效（a7r3-custom-shutter）

**原理**：运行时 `.rel.plt` GOT 原子指针替换 hook 曝光开始事件 `START_EXPOSURE_NOTIFY`（`libObj.so+0xa363c9`），零栈帧汇编跳板，16 ms 端到端延迟。

**AudioIP 编解码**：32 字节帧 = 1 字节头（低 4 位 shift 0..12；bit 4 = 一阶预测器）+ 31 个 `int8_t` 残差（64 字节对齐），24 kHz 单声道，往返 SNR > 50 dB。

**SD 资产**：`A7R3MOD/MEOW1.BIN`（或 `SOUND1.BIN`）、`A7R3MOD/FOCUS1.BIN`（或 `SOUND2.BIN`），64..25,600 字节（64 B 对齐，~1.03 秒）。

**动态盘符**：`Fsys_GetDriveLetter("/dev/mmcb")` 动态解析 `'A'..'Z'`（SD 可能是 A: 或 B:）。

**双队列连拍抢占**：`loop_sid` + `loop2_sid`，50 ms 事件年龄上限，优先级 3（低于原厂告警优先级 6）。

**电源域自愈**：处理 `dmm.ko` 重置 `relation→0xffffffff`、RTOS 重建 7 行音表、混合半保留状态 `[mode=1, mode=4]`（`domain_mixed_1_4_recovery`）、无卡唤醒 `LP_WAKING` 空资源重绑死锁。

### 6.3 原生菜单 UI（a7r3-native-ui）

**View 0xFFC**：自建 27 槽 C++ vtable + RTTI 头（基类跨度 0x28），注册独立视图工厂 `A7ProductViewFactory21`。

**渲染**：`WidgetServer` 专用层 + 24pt UTF-8 字体资源 `0x02066003` + 8 个 `Label` widget（各 0x370 字节）。UI 限制：仅 `GEN_Label`（槽序 = z 序），**42 个 label**，**14 个字体记录（13 已用）**，label 文本 ≤ 63 字节。

**路由**：只读遍历 `ViewMenu`（0xAA）三级 `SettingNode` 树定位目标项（`procid==0xa8`），原子 CAS 挂载路由名 `@VFFC`；提供一键回退到原厂设置页（`stock_open.cpp`）。

**菜单项**（6 行）：关闭 / 自定义音效 1 / 自定义音效 2 / 自定义音效 3 / 重新加载 SD 卡 / 相机提示音。

**V7 菜单**：7 项左栏（快捷/拍摄/对焦/连接/播放/系统/原厂）+ 12 格快捷项 + 3 段选项栏 + 底部提示。字体 16/20/24pt，选中项橙色。

**跨模块**：`RTLD_NOLOAD` 发现后端音频服务，`REVOKE → DRAIN → REBIND` 异步事务围栏。

### 6.4 硬件 3D LUT（核心成果）

#### 6.4.1 格式规格

- **网格**：5×9×9 = 405 点
  - Y 轴（5 点）：`0, 64, 128, 192, 256`
  - Cb/Cr 轴（各 9 点）：`-128, -96, -64, -32, 0, +32, +64, +96, +128`（步长 32）
- **字格式**：32 位 LE `((Y&0x7F)<<16)|((Cb&0x7F)<<8)|(Cr&0x7F)`，有符号 7 位（−64..+63）
- **端点保护**：`y_idx==0` 负增量归零；`y_idx==4` 正增量归零
- **8 bank 奇偶交错**：`bank = ((y&1)<<2)|((cb&1)<<1)|(cr&1)`，支持 2×2×2 立方体单周期并行读取

| Bank | (y,cb,cr) | 半网格 | 词数 | 字节 | 字节范围 |
|---|---|---|---|---|---|
| 0 | (0,0,0) | 3×5×5 | 75 | 300 | 0x000..0x12C |
| 1 | (0,0,1) | 3×5×4 | 60 | 240 | 0x12C..0x21C |
| 2 | (0,1,0) | 3×4×5 | 60 | 240 | 0x21C..0x30C |
| 3 | (0,1,1) | 3×4×4 | 48 | 192 | 0x30C..0x3CC |
| 4 | (1,0,0) | 2×5×5 | 50 | 200 | 0x3CC..0x494 |
| 5 | (1,0,1) | 2×5×4 | 40 | 160 | 0x494..0x534 |
| 6 | (1,1,0) | 2×4×5 | 40 | 160 | 0x534..0x5D4 |
| 7 | (1,1,1) | 2×4×4 | 32 | 128 | 0x5D4..0x654 |

**总计**：405 词 = 1,620 字节 = `0x654`

#### 6.4.2 写入方法（与 RTOS 相同）

```
base+0x15d40 ← 1           // 进入写控制状态
写 8 段到 base+0x17000/0x17200/.../0x17800（长度 300/240/240/192/200/160/160/128）
base+0x15d40 ← 0           // 退出
```

Linux 侧用 `/dev/mem`（O_SYNC）`mmap2` 从 `base+0x15000` 映射 3 页。**窗口只写不可读**（回读是常量）。

两个实例基址：`0xF3000000`、`0xF3100000`（必须都写）。

#### 6.4.3 盯梢机制（Watcher）

- 常驻子进程监听门控寄存器 `+0x15d40`，相机写完立即回写
- `LB_FB_US=3000000`（3 秒）事件驱动安全网（原来 20000 = 20 ms 太频繁导致持续扫描线）
- `LB_WATCH_SLEEP_US=10000`（10 ms nanosleep，消除 20 分钟 100% CPU）
- `LB_WATCH_MAX_S=86400`（24 小时自毁上限）
- `wait4_(-1,0,1)` 僵尸回收

**扫描线机制**：帧中 LUT 恢复撕裂一行，仅当 Y 增量 ≠ 0 时可见。内置暖调/清冷表 `d_y=0` 所以无线；`--luma` 全效果表有线。**默认 chroma-only 无线，`--luma` 显式选择全效果。**

#### 6.4.4 菜单档位

| 档位 | 含义 | 表 |
|---|---|---|
| 0 | 原厂 | 中性表（watch 停止） |
| 1 | 暖调 | `lut_warm_table.h` |
| 2 | 清冷 | `lut_cool_table.h`（红 −6%，蓝 +10%） |
| 3 | 自定义 | `/setting/a7r_lut{0,1}.bin` 双槽 |

#### 6.4.5 持久化

- **文件**：`/setting/a7r_lut.bin`（legacy slot0）、`/setting/a7r_lut0.bin`、`/setting/a7r_lut1.bin`
- **描述**：`/setting/a7r_lut{0,1}.name`（GBK ≤ 32 字节）
- **档位**：`/setting/a7r_lut_opt`（2 字节：opt, slot）
- **开机钩子**：`product.c` 1176-1179 行，`LUT_BOOT_ALIVE()` 强制 boot 期跑 timer，读 opt 文件自动 `lb_menu_set`
- **写入**：`O_TRUNC`（0x241），**修复前用 `O_APPEND`（0x441）导致文件增长到 12 字节、开机读到陈旧头部**

#### 6.4.6 当前部署状态

| 项目 | 值 |
|---|---|
| 产品模块 | `liba7r_menu_product_v21.so` sha1 **`91a8826d273274cae7026530df0ee67ce2b0b45b`** |
| libproFA | `40bc45d968ab7d05effede39aa6033b7ed7265d3` |
| `.good` 回滚 | `b1f1bc92`（未同步到 91a8826d） |
| slot 0 | Golden Hour `95a855b9`（full-look `--luma`） |
| slot 1 | Miami Blue `53bd3e46`（`--luma`，Y 峰值 70 > ±63，3 处裁剪） |
| opt 文件 | `\x03\x00`（自定义 + 槽 0），sha1 `688934845f22049cb14668832efa33d45013b6b9` |
| lutboot trace | **已验证**：`16.985 lutboot 00000003 00000000`（opt=3, slot=0） |

#### 6.4.7 PC 端工具

- `tools/lut/cube_to_bin.py LOOK.cube -o a7r_lut.bin [--preview p.png] [--scale 0.8] [--push] [--slot 0|1] [--luma]`
  - .cube（17/33/65³，DOMAIN_MIN/MAX）→ 网格点 YCbCr→RGB→cube 三线性→回 YCbCr→delta→有符号 7 位钳位→槽序 1620 B
  - **delta 基于色域钳位后的输入**（网格角落超色域，钳位效应不能泄漏到 look）
  - 默认 chroma-only（丢弃 Y delta），`--luma` 显式选择全效果
  - `--push` 推到相机 `/setting` + `/tmp`
- `tools/lut/test_cube_to_bin.py`（9/9 测试）
- `tools/lut/photo_map.py`（照片色偏分析）

### 6.5 全界面触控（a7r3-full-touch）

**原理**：在 `ViewSystem+0x14` 建立单一输入回调桥。每个触控采样先原样传给原厂处理器（保留取景器 AF 和双击缩放），再按当前顶层活跃视图路由。

**20 ms 围栏**：`rt_fence_guard` 单次定时器确认异步 GUI 队列完全排空（`count==head==tail==0`, `buttons==0`, `token==-1`）后才投递私有信封事件。

**覆盖范围**：
- 系统主菜单 `MENU 0xAA`（640×480，7 个标签 91px 宽 / 86px 间距 = **5px 重叠**）
- `Fn` 快捷面板 `0x44`
- 二级参数滑块/转盘 `IroiroCon 0x60`
- 原生自定义菜单 `View 0xFFC`
- 回放缩放 `ViewZoomPb 0xD3`（JPEG `m_contType=5` + RAW `m_contType=15`）

**V17 双指缩放快速路径**：
1. 双指按下记录 `baseline2`，双重读验证 E9/Stream vptr 和 `m_contType ∈ {5, 15}`
2. 运动帧计算 `64*span2 >= 81*baseline2`（1.125×）或 `81*span2 <= 64*baseline2`（0.889×）
3. 低于阈值 → `NO_PLAN` 提前退出（0 次 canvas 查询）
4. 越过阈值 → 验证 `mouse0` 围栏、队列空、4 接触点在 ZoomPb canvas 内 → 同步分发 `0x130d3004`/`0x130d3003`

**原厂 18 步放大表**：`[100, 110, 120, 130, 150, 170, 200, 230, 270, 310, 350, 400, 460, 510, 580, 640, 720, 800]%`

**版本演进**：V1-V6（主菜单/Fn/参数栏触控）→ V7-V10（A7TBM001 冷启动清单 + 48px 热区扩展）→ V12-V15（双指识别器 + 4× canvas 所有权 + mouse0 围栏）→ V16（RAW `m_contType=15`，首次真机成功）→ **V17（冻结，主菜单回调峰值 5606µs → 1152µs，4.86× 加速）**

**已知边界**：单指平移由原厂处理；固件版本硬绑定 3.10（SHA256 不匹配则 Fail-Closed 中止）。

### 6.6 景深合成（最终以 PC PTP 全链路交付）

#### 6.6.1 机内方案：全部失败

| 方案 | 结果 |
|---|---|
| `libInfraRemote.so` `SendSyncSetPropValEvt(0xD2D1, step)` | 始终返回 **−1020**（0xfffffc04），即使手动开启 PC Remote |
| `SendSyncControlEvt(0xD2C1/0xD2C2, 2)` | 同上 −1020 |
| `GetCapturedInfo()` | 同上 −1020 |
| MWF `ObjIf::IssueCommandSync`（cateId 0x610c / msgId 0x15 或 0x14） | `GetInstance("ObjCamera")` rc=0 obj=0x200bc700；**IssueCommandSync rc=4**，镜头不动 |
| pm 通道 297（焦点步进） | 可写但异步（0.5 s 后才生效），镜头不动 |
| pm 通道 529（间隔拍摄） | 写入无效（读回 1）→ 只能用原厂菜单页关闭 |
| pm 通道 530/531/532 | 读写都失败 |
| 循环 PTP/IP 15740 | 架构上可行（PTP/IP 和 Wi-Fi 都在 Linux 侧），但运行时监听未证实；服务模式与 Wi-Fi 互斥 |

**结论**：机内自动景深合成放弃。`IssueCommandSync` rc=4 说明门在对象/会话层（ObjCamera 未启动/连接，或调用进程缺 MWF 会话），不是消息码问题。

#### 6.6.2 PC USB-PTP 全链路（最终交付）

**驱动**：Zadig 把相机（054C:0C33，PC Remote）换成 **WinUSB**；端点 bulk IN `0x81` / bulk OUT `0x02` / interrupt `0x83`；USB3.1 maxpkt 1024。

**初始化顺序（关键！）**：
```
OpenSession(0x1002, session 1)  // 0x201E = 已打开也算成功
→ GetDeviceInfo(0x1001)          // 必须！跳过会导致所有命令 NAK
→ SDIO (0x9201 param 1,2 / 0x9202 0x12C / 0x9201 param 3)
→ 0xD2D2 {2,0} MF
```
**不先发 class reset 0x66/0x67**（这是之前"USB3 不工作"的真因）。

**控制码**：

| 码 | 含义 | 数据 |
|---|---|---|
| `0xD2D1` | Near/Far 焦点步进 | int16 LE，**正 = 远 / 负 = 近** |
| `0xD2D2` | AF/MF Hold | `{2,0}` = MF / `{1,0}` = 释放 |
| `0xD2C1` | S1 / AF 半按 | `{2,0}` 按 → 1.4 s → `{1,0}` 放 |
| `0xD2C2` | S2 / 快门 | `{2,0}` 按 → 250 ms → `{1,0}` 放 |
| `0xD2C7` | RequestOneShooting | AF 状态有效，**MF 不触发** |
| `0xD2D7`/`0xD2D8` | Focus Step Near/Far | 按钮 Down→Up |
| `0xD222` | 静态影像保存目的地 | — |
| `0xD215` | Shooting File Info | 0=无 / 1-0x7FFF=有文件 / **bit 0x8000 = 可取** |

**步进粒度（真机实测，用户看焦点刻度）**：
- ±1 静默忽略（rc 0x2001，指示灯闪烁，不动）
- ±2 最小有效（轻微）
- ±3 精细可用
- ±4/±5/±6 正常范围，6 = 安全上限
- ±7 第二次按下非线性跳到底

**焦点位置不可读**：`0x9209` GetAllDevicePropData（66 属性）无焦点位置；`0x1015`/`0x1016`/`0x9204` 全部 STALL。只能按步数计数。

**下载（官方 PTP2）**：`0xD215` bit 0x8000 置位后，对**固定句柄 `0xFFFFC001`** 发 `GetObjectInfo(0x1008)`/`GetObject(0x1009)`，循环直到队列为 0。大文件必须 **1 MB 分块读**（单次 85 MB 读会 EIO）。

**关键规则**：传输缓冲区有未取文件时**相机拒绝新快门** → 工具必须先 `drain_stale()`。

**工具**：`tools/ptp/usb_bracket.py --symmetric K --step S --settle 2.5 [--download DIR] [--no-center] [--no-af] [--keep-mf] [--dry-run]`

**对称包围序列**：AF 锁定主体(0) → MF 冻结 → 拍中心 → 近侧 K 张（每张 `-S`）→ `+S×K` 静默返回 0 → 远侧 K 张（每张 `+S`）→ `-S×K` 静默返回 0 → 退出 MF 回 DMF。**总张数 = 2K+1**。

**典型参数**：微距 S2 K4（9 张 ±8）/ 常规 S3 K3（7 张 ±9）/ 中等 S4 K3（7 张 ±12）/ 快速 S5 K2（5 张 ±10）/ 极端 S6 K2（5 张 ±12）。

**验收**：`--symmetric 2 --step 5` → 0/-5/-10/+5/+10 共 5 帧，每帧 JPG（~16 MB）+ ARW（~85 MB）自动落盘，`stack.py` 直接产出 3000×2001 合成图。用户确认「完美」。

**融合**：`tools/dof/stack.py <文件夹> -o 合成.jpg [--align] [--max-side 3000]`（PIL 读中文路径；opencv `cv2.imread` 不支持非 ASCII 路径）。

#### 6.6.3 手机端：全部失败

| 方案 | 结果 |
|---|---|
| Wi-Fi PTP/IP 15740 | 端口扫描：**只有 10000 开放**（orb-server HTTP Web API）；15740/80/443 全关。`getAvailableApiList` 无 setFocusMode / 手动步进 → **Wi-Fi 无法做焦点包围** |
| Android UsbManager（Kotlin） | 枚举成功（class 6/1/1，PID 0C33），权限授予，**bulk OUT 第一个命令就 −1**。SET_CONFIGURATION / CLEAR_FEATURE / SET_INTERFACE / 异步 UsbRequest 全部失败 |
| 原生 ARM libusb（root + usbfs） | 控制传输 OK，**bulk OUT 始终 ETIMEDOUT**。试过 argallo 的 resetDevice（0x21/0x64 + 0x21/0x66 + CLEAR_HALT + drain）、两根 OTG 线、SuperSpeed 确认、端点正确 |
| 充电 hub | hub 回灌 VBUS → 手机进入充电/外设模式（`data_role=0`），无枚举 |

**结论**：**MediaTek xHCI 主机 ↔ a7R3 bulk 不兼容**，不是协议/代码问题。手机线关闭，PC = 交付方案。

**"连接"能力分级**（用户曾混淆）：
1. **PC + USB（WinUSB + libusb）** = 唯一实现完整功能的主机（控制 + 焦点 + 拍摄 + 自动下载）
2. **手机 + Wi-Fi** = 只连到 HTTP API，无焦点能力
3. **手机 + USB/OTG** = 只到枚举 + claim，bulk 从未工作

### 6.7 4K60 探索（负面结论 + 总线隔离）

**结论**：真 4K60 **未实现**。所有补丁 `installable = false`。

**关键发现**：
- 传感器 46 个模式；4K 家族：APS-C Mode 19/31（3976×2236）、全幅 Mode 76/77（5176×2924）
- 编码器资源表 #1（148×100B）所有 12 个 3840×2160 行 `coding_frame_rate ∈ {2,3,5}`，max H.264 **Level 5.1**
- Level 5.1 max MB rate 983,040 MB/s vs 4K59.94p = **1,942,056 MB/s** → 需要 Level 5.2
- 选择器 `0x639e2608` 找不到 4K rate 0/1 行，**静默回退到 rate=2（29.97p）**
- 唯一候选 A：Mode 76 H770/V780（CS ratio 100/100 无溢出，LC 窗口 4271/68/4003，余量 200 ticks ≈ 0.781 ms）
- **反直觉事实**：APS-C Mode 19 比全幅 Mode 76 **更慢**（原厂活跃窗口 21.739 ms vs 15.635 ms）
- 6 个伪帧计数器全部证伪（`getBrokenFrameCount` 硬编码返回 1；`SyncInitial Count` 只在 init 握手累加；SIO Callback 只确认串行寄存器 TX FIFO 排空；IRQ 计数器只数 ISR 入口；APB3 时基不能作帧完成代理）
- 编码器 `state 5` 挂起：传感器仍 25 fps，RTOS 表降级到 29.97p，`0x639ed2d8` 无超时轮询，Start/Stop 共用一个信号量，`0x639e9184` 错误穿透伪造成功
- 6 个原厂异常停止/缓冲回收路径隐患（`ImolaStopVcdBus` 无超时、8 位短键 ABA 误删、DMM 共享区保留 + `+3` 陷阱、SGC reset 无条件重启、NOAUTOEN 假屏蔽、PL080 DMA7 漏检 bit 17 ACTIVE）

**`br_native_fence_only` Fail-Closed 隔离**：371+ 离线集成测试。四层防御：总线围栏 + 状态门（159 例）、SGC 停止 + 双重准入（145 例）、NOAUTOEN + LiRO 桥（21 例）、GIC 自然排空 + DMA7 见证（46 例）。**永不向 `host_integration_gate.S` 发清理许可码 1**。

---

## 7. 关键失败与教训

### 7.1 致命级

| # | 失败 | 根因 | 教训 |
|---|---|---|---|
| 1 | 首个 canary SIGSEGV → 整机硬件复位 | `ld-2.11.2.so` 每个 range 入口无条件重读 `DT_RELCOUNT`，把 `R_ARM_JUMP_SLOT` 当 `R_ARM_RELATIVE` 快路径处理；`DT_BIND_NOW` 跳过 lazy resolver init → `GOT[2]==0` → PLT0 加载 0 → PC=0 | 链接后强制 `DT_RELCOUNT=0`；禁止隐式构造函数；QEMU ARM 沙箱验证 |
| 2 | `/usr` remount ro 返回 EBUSY | `rename()` 覆盖被 mmap 的文件 → 旧 inode `nlink==0` 孤儿 | 替换前 `link()` 保留（`nlink>=1`） |
| 3 | 拔电池丢文件（libproFA + opt） | `/usr` 处于 rw 状态时拔电池撕裂 ext2 | **部署后必须 remount ro + sync**，再有任何断电 |
| 4 | netlog fork 构建导致服务模式每次挂起 | 常驻 fork 子进程与 USB 服务模式冲突（黑屏 + SD 灯常亮 = 挂起不是砖） | **永远不要 ship always-fork 探针** |
| 5 | `/tmp_bt` 截断上传（57,344 B） | 1 MiB tmpfs 满 | 永远不执行部分 ELF；重传后验证 SHA256 |

### 7.2 诊断级

| # | 失败 | 根因 | 教训 |
|---|---|---|---|
| 6 | 30 个闪存块分歧 | 在线获取期间 RW vfat `nflasha2` 后台刷新 | 只调和稳态块；几何证明分歧范围 |
| 7 | USB3 `Errno 5` | `ep.read(516)` 不是 `wMaxPacketSize=1024` 的倍数 | 读缓冲对齐端点包大小 |
| 8 | CA10 → 重启 → PTP | USB 模式只在 RAM，NVRAM 仍是 PTP | `cam.saveBackup(0)` 持久化 `0x0107001f=0x02` |
| 9 | 删除文件重启后复活 | WBI1 休眠快照缓存了陈旧 VFS dcache/icache | `image_drop`（清零 `wbi4` 前 512 B）+ 干净冷重启 |
| 10 | `v3` error 15 | ARM `O_DIRECT=0x10000` 从 x86 头文件误抄；VFAT 拒绝 | 所有 syscall 常量在 QEMU ARM guest 验证 |
| 11 | `/usr` 假 ENOSPC | 块位图陈旧 used 位（77 free vs superblock 991） | ext2 无日志，异常断电撕裂元数据 |
| 12 | 坏镜像导致假"损坏"结论 | `dd bs=1M` 忽略 `skip` → 200 个相同块 | **每块必须验证唯一性 + ext2 magic**；`unique_chunks` 报告 |
| 13 | `error 11` | `0xbd18` 分配触发 `brk` 堆增长，缓存的 `/proc/self/maps` 未含新地址 | 任何分配器调用后立即刷新 `np_check` |
| 14 | `owner error 37` | `O_SYNC mmap2` 映射为 writecombine，读到陈旧 DRAM | 用匹配缓存属性；单次 `pread64` |
| 15 | 冷唤醒 `MAT_FAILED 0x102` | `LP_WAKING` 重绑拒绝 + `manual_pause` 互等 | 资源完全为空时允许配置意图记录 |
| 16 | 拔电池 `error 34` | 原厂在 bundle `START` 前预排队 `LO_INACT` | 暂停态组装 + epoch 对齐的 `native_inact_act` 第二就绪路径 |
| 17 | 低电量回滚 `reason=2` | "STARTED 无 ACCEPTED" 被当成代码崩溃 | 严格有界的单次跨 epoch 重试 |

### 7.3 触控级

| # | 失败 | 根因 | 教训 |
|---|---|---|---|
| 18 | V1 5 字节补丁无效 | 作用域仅限 `IroiroCon(96)`；`viewUnified4` 根本未映射；MENU 行 21 个事件位全 0 | 作用域追踪 + 活体 widget 树转储 |
| 19 | V8 `bootstrap_failed=207` | 16 字节指令锚点字节 13-14 掩码不匹配 | 锚点自检 + 干净自卸载 = 零附带损伤 |
| 20 | V9 手指测试不可靠 | 91px 标签在 86px 间距上 = 5px 重叠被歧义规则吞掉；12×14 / 8×16 目标太小 | 键盘导航矩形 ≠ 手指命中框 |
| 21 | V10 触控从未加载 | 硬编码 `"B:/A7R3MOD"` 而 `Fsys_Mount` 动态分配 | 永远不硬编码外部设备标识符 |
| 22 | V11 ~2 s 延迟 | 每 Down 5× maps 扫描 + 3× registry 遍历（15 opens / 575 preads）；单次 maps 读 23.9 ms | 段内记忆化快照（6 opens / 326 preads） |
| 23 | V13 捏合无效 | `@M0E9` 内容 ID 在正常缩放回放时是哨兵 `0xFFFFFFFF` | 用 `STREAM_FILE88B` 指纹替代通用 CID |
| 24 | 离线 V14 会失败 | 捕获的 widget 是子 `GEN_Button`（`parent+0x1c0`），逻辑 ID 在外层 `PAS_TouchPosition` | 只读预闪存采样（196 帧）——活体布局验证前不发布 |
| 25 | V14r2 捏合阻塞 stage=8 | 捏合在按住时动作，MSS 合法持有 token 0..3 | 按住态所有权证明（`pb_held_gui.c`） |
| 26 | V15 无动作 | 测试照片是 `.ARW` RAW（`m_contType=15`），白名单只允许 JPEG `5` | 枚举 `{5, 15}`；类型保留在租约键 |
| 27 | V17 仍不够好 | 128 ms ticker 和 ±12.5%/−11.11% 阈值未改；原厂 M059 异步重裁剪未测 | 单变量实验不要留主导变量不动 |

### 7.4 流程级

| # | 教训 |
|---|---|
| 28 | **软件自检绿 ≠ 物理行为对** — 只有离线物理交互和断电测试算数 |
| 29 | **stub-free 原生机器码执行**是发现静默 8 位截断、回绕、窗口溢出的唯一方式（`300 & 0xFF = 44`） |
| 30 | 任何硬编码外部标识符可通过安全门级联成全局拒绝 |
| 31 | 只读预闪存采样和暂扣构建防止无用的持久写入 |
| 32 | **一次受控 RAM 实验可被一次重启抹除**，但产出的跨核真相静态分析永远无法产生 |
| 33 | **命令返回 OK 不等于意图效果** — 0xD2D2/0x500A 焦点模式写全部返回 0x2001 但相机仍是 AF-A；重复 capture-press 无 release 返回 OK 三次但只拍一张并卡在半按 AF |
| 34 | **永远不要质疑用户已确认的物理动作** — 用户说"我手动关机重启了"而我用 uptime 质疑，被骂「傻逼啊…你他妈老质疑我干嘛」；真实原因是服务模式启动不加载菜单模块 |
| 35 | **shell reboot 丢失刚改的相机设置** — Sony 只在正常关机时刷 `Backup.bin`；用户每次设好大容量存储，我们一 reboot 就回退到电脑遥控（用户：「就是你害的」） |
| 36 | **"之前能连上"的记忆混淆了三个能力层级** — PC USB = 完整功能；手机 Wi-Fi = 只有 HTTP API；手机 OTG = 只到枚举。手机从未有过控制能力，不是回归 |

---

## 8. 当前状态（2026-12-14 18:3x）

### 8.1 相机上的组件

| 路径 | 大小 | SHA | 角色 |
|---|---|---|---|
| `/usr/lib/libIMDB.so` | 61,840 B | `f2620309…` | 185 条模块表 |
| `/usr/bin/a7r-boot-guard-v21.elf` | 52,516 B | `eb661c3e…` | 双槽守卫 |
| `/usr/lib/liba7r_startup_full_v14.so` | 79,028 B | `c68e7109…` | 启动协调器 |
| `/usr/lib/liba7r_full_exit_bridge_v14.so` | 2,384 B | `41d3fbcc…` | 唯一 DT_FINI 桥 |
| `/usr/lib/liba7r_touch_full_runtime_v7.so` | 161,576 B | `27db9835…` | V17 触控核心 |
| `/usr/lib/a7r_touch_boot_v1.bin` | 128 B | `ae34692d…` | A7TBM001 清单 |
| `/usr/lib/libproF9.so` | 7,188 B | `10b41c23…` | 触控遥测 sidecar |
| `/usr/lib/liba7r_capture_fresh_v12.so` | 93,468 B | `f322d3e9…` | 快门音频核心 |
| `/usr/lib/liba7r_menu_product_v21.so` | 154,244 B | **`91a8826d…`** | 菜单 + LUT（**当前部署**） |
| `/usr/lib/liba7r_menu_product_v21.so.good` | — | `b1f1bc92…` | 回滚版本（未同步） |
| `/usr/lib/libproFA.so` | — | `40bc45d9…` | canary |
| `/usr/lib/liba7r_sd_refresh_review.so` | 8,048 B | `1c2e9fe8…` | SD 刷新 |
| `/usr/lib/liba7r_sd_refresh_runtime_v2.so` | 11,416 B | `b7d03249…` | SD 刷新运行时 |

### 8.2 /setting 文件

| 文件 | 内容 | SHA1 |
|---|---|---|
| `a7r_lut.bin` | Golden Hour（legacy slot0） | `95a855b9…` |
| `a7r_lut0.bin` | 缺失（legacy 回退工作） | — |
| `a7r_lut1.bin` | Miami Blue | `53bd3e46…` |
| `a7r_lut0.name` | "Golden Hour" | — |
| `a7r_lut1.name` | "Miami Blue" | — |
| `a7r_lut_opt` | `\x03\x00`（自定义 + 槽 0） | `688934845f22049cb14668832efa33d45013b6b9` |

### 8.3 /usr 文件系统

- 修复两次（50 块 + 14 块），当前 `e2fsck -n` 干净
- free **7714** 块（~7.7 MB）
- 64 KB 分配测试成功（假 ENOSPC 已治愈）
- **ro 状态**（部署后必须 remount ro）
- 拔电池（ro + synced）无损伤

### 8.4 持久化

| 数据 | 位置 | 跨拔电池 | 机制 |
|---|---|---|---|
| LUT bin + 档位 | `/setting`（sync vfat） | **是** | 直接文件 I/O |
| boot marker | `/tmp`（sync vfat） | **是** | — |
| trace | `/tmp`（append-only） | **是** | ftruncate >150000 B |
| 菜单主体 | `/usr`（ext2 ro） | **是**（ro 时） | — |
| Sony RTOS 设置（DMF/对焦区域/自定义键/USB 模式） | RTOS RAM → `/setting/Backup.bin` | **否** | 只有正常关机才刷盘 |

**拔电池后"菜单没出现，放一会再开又好了"** = 内部电容充电延迟，不是文件丢失。

### 8.5 已验证 / 未验证

**已验证**：
- S0b 模拟器：0/405 词差异（两个基址）
- 模拟器 opt-in LUT 显示：A/B + 回归（0/307200 像素差异）
- 真机暖调：照片 R−G +5.3 / G−B +6.3
- 菜单接线：原厂/暖调/清冷/自定义四档
- 持久化：`lutboot 3 0` trace 确认开机自动应用 Golden Hour
- 扫描线修复：`LB_FB_US=3s` + full-look `95a855b9` → 持续扫描线消失
- PC PTP 景深合成：5 帧 + 9 帧验收，3000×2001 合成图
- /usr 修复：64 KB 分配 OK

**未验证 / 待办**：
1. `.good` 仍是 `b1f1bc92`，未同步到 `91a8826d`
2. 长时间运行（小时级）、睡眠/唤醒、拔电池持久化未长测
3. 快门/风格切换后瞬时单行闪烁（被刷新掩盖）— 已接受为非故障
4. Miami Blue LUT 3/1215 裁剪值（Y 峰值 70 > ±63）— 可选 `--scale 0.9`
5. 菜单长按、触控翻页、睡眠/长期稳定性从未验证
6. `libproF9`/F910 触控 sidecar 仍返回 `result=23`（sidecar 看不到 RTLD_LOCAL 加载的运行时）
7. `libproBD`/BD10 音频诊断通道阻塞（Senser ProductInfo 拒绝 320 B 请求 → error 128）
8. SD 卡根 `DISABLE_MODS` 物理应急开关**从未实现**（仅计划）
9. `LUT_EVAL.md` §6 矛盾：224/405 非零 RTOS 启动表 vs camcore 模型读 0 — 未解决
10. 13 个菜单项缺日文原名；`v7_screen.c` 旧标签名；WP6
11. 清理：`dumps/ptp_dl*`/`ptp_shots*`（~1 GB）、`C:/tools` 安装器、手机 `/data/local/tmp/ptp2_arm64+shots`

---

## 9. 红线与规则

### 9.1 硬件红线

1. **不改原厂磁盘可执行代码/内核**：`uImage`/`vmlinux.bin`、`av-cam.bin`、`im.elf`、`libObj.so`、`viewUnified*.so` 的 `.text` 段
2. **所有 Zig 编译 `.so` 必须 `DT_RELCOUNT=0`**；禁止隐式全局构造函数；无 RWX 段
3. **写 `/usr` 必须用 `link()` 保证 `nlink>=1`**，否则无法 remount ro
4. **绝不硬编码 SD 卡盘符**；用 `Fsys_GetDriveLetter("/dev/mmcb")` 动态解析
5. **硬件 3D LUT / 色彩改动必须在关机前自动复位**（防污染 `Backup.bin`）
6. **兼容冷启动**（早期 `LO_INACT`）
7. **服务模式禁止**：`bk w`、`bk patch`、`bk unlock`、`tweak`；`push` 只能到 `/tmp_bt`
8. **部署后必须 remount `/usr` ro + sync**，再有任何断电

### 9.2 会话规则

1. **不主动动实体相机**；每步相机操作先说明再做；用户说「开始/可以装/插好了」才装
2. **回复中文、简短**；末尾 1-2 行说跳过/未验证内容
3. **不碰 `graphics.c`/`lean_view.c` 的 create/observe/destroy 生命周期**（须与 `build/round2-backup/graphics.c.gfx22` 一致）；加 API 要同步 `tools/preview/harness.c`、`preview.py`
4. **不用 opencode / 本地 LM Studio**；网页只走 ego-browser，不用 WebSearch/多智能体
5. **别 `ls` 项目根目录**（几百个临时文件会截断输出）
6. **用户明确拒绝「用其它相机参数替换 LUT」**（WB 偏移/创意风格/图片配置文件），别再提
7. **PowerShell 给用户的命令放单独 powershell 代码块**
8. **模拟器能验的不要推真机**
9. **一次重试后停止**（用户：「再试一次…如果还是拒绝就收掉」）
10. **永远不要质疑用户已确认的物理动作**；仪器读数矛盾时查机制，不要求用户重做
11. **shell reboot 只在无待落盘设置 + `/usr` ro 时安全**；否则用正常电源循环
12. **不要 ship always-fork 探针**（与服务模式冲突）
13. **危险确认字符串 `ILCE-7RM3` 必须用户亲自输入**；不用 `--yes` 绕过

### 9.3 用户画像

- 中文沟通，要简短回复 + 明确跳过/未验证尾巴
- **不懂相机操作**：真机会话必须几乎不需要他们操作（最少步骤，每步先说明）
- 硬件操作全部 gated；授权后放手（root 手机、工具链安装、驱动更换）
- 用物理努力和设备负担评判设计：拒绝 SD 卡摆渡 LUT 导入，选 USB 直推
- 要机内实现而非外部遥控（拒绝 ESP32/Wi-Fi 方案）；PC 工具只做相机做不了的
- 功能卡住时要深度研究（"深度研究一下"），提供参考文档；偏好一次决定性实验而非多轮增量
- 用等待时间衡量浪费（"很多时候都是在等你"）：要 fail-fast 工具、短超时、进度打印、一条命令流程
- 破坏性修复前要原因和权衡（"肯定是有个原因的吧"、"有什么影响，修好有什么好处"）
- 相机卡死时拔电池（非干净断电）→ 可能撕裂文件系统元数据
- 监控会话长度，主动要求开子会话；要求「你列一下」优先级清单
- 硬件实验前要后果 + 保护 + 明确「不能保证什么」（从不接受"零风险"说法）
- 出错时问「你是搞了啥才会这样」→ 要直接认领变更和机制，不要推诿
- **对质疑其物理动作反应强烈**（骂人）→ 信任他们的报告
- 授权长时间离线自主运行（"没干完别停"）+ 最终安全自审

---

## 10. 工具清单

### 10.1 部署/服务

| 工具 | 用途 |
|---|---|
| `tools/deploy_so.py` | `.new+mv` 安全部署（push `/tmp_bt` → cp `.new` → sha1 → mv → marker → sync → ro → reboot） |
| `tools/test_deploy_so.py` | 7/7 离线测试 |
| `tools/svc/svc_daemon.py` | 服务模式守护进程 |
| `tools/svc/svc_auto.py` | `start_daemon` / `kill_stale_daemons` / `send` |
| `tools/svc/senser_session.py` | `Senser.from_msc()` / push / pull |
| `tools/svc/pull_trace.py` | **最可靠的 trace 拉取** |
| `tools/pull_partition.py` | 分区镜像拉取（bs=1024，每块唯一性验证） |
| `tools/fix_usr_blocks.py` | 定向元数据块写回（ro 下，abort-on-failure） |

### 10.2 LUT

| 工具 | 用途 |
|---|---|
| `tools/lut/cube_to_bin.py` | .cube → 1620 B bin（`--slot` / `--push` / `--luma` / `--scale`） |
| `tools/lut/test_cube_to_bin.py` | 9/9 测试 |
| `tools/lut/photo_map.py` | 照片色偏分析 |
| `tools/lut/read_survey.py` | 只读寄存器解析 |

### 10.3 景深合成

| 工具 | 用途 |
|---|---|
| `tools/ptp/usb_bracket.py` | **主交付**：对称包围 + PTP2 自动下载 |
| `tools/ptp/usb_ptp.py` | PC pyusb 客户端 |
| `tools/ptp/sony_props.py` | `0x9209` GetAllDevicePropData 解析 |
| `tools/ptp/ptpip.py` | PTP/IP 协议核心（Wi-Fi） |
| `tools/ptp/simcamera.py` | 本地模拟相机 |
| `tools/ptp/test_ptp.py` | 9/9 离线测试 |
| `tools/ptp/bracket.py` | 包围 CLI |
| `tools/ptp/ptp2_native.c` | 原生 ARM libusb 客户端（手机） |
| `tools/ptp/android/` | Kotlin App（minSdk 26，8/8 测试，APK ~834 KB） |
| `tools/dof/stack.py` | 融合（PIL 读中文路径，`--align` / `--max-side`） |

### 10.4 模拟器

| 工具 | 用途 |
|---|---|
| `tools/emu/try_build.sh NAME BUILD_DIR keys…` | 运行 |
| `tools/emu/mksnap.sh` | 快照 |
| `build/round3/s0b_verify.py` | S0b 验证（内联 helper，**不要 import s0_probe**） |
| `build/round3/lut_preview.py` | 离线预览 |
| `build/round3/lut_view_check.py` | A/B 对比 |
| `build/round3/qemu_lut_view_patch.py` | opt-in 补丁重打 |
| `build/tmp/q.sh` / `tails.sh` / `regs.sh` | trace 查询 |

### 10.5 研究

| 工具 | 用途 |
|---|---|
| `build/tmp/research/displt.py` | PLT→导入名解析反汇编（**映射不完美**，只信两处互证的常量） |
| `build/tmp/research/elfdis.py` / `disfunc.py` / `disfunc2.py` / `findconst.py` | ELF/ARM 反汇编 |
| `tools/sony_crsdk_v2.02.00/` | Sony Camera Remote SDK（**INF 不含 0C33**，SDK v2 不支持 a7R3） |
| `tools/sdkwork/` | CrSDK 解包（Cr_Core.dll 118 个 flat C 函数，ctypes 可调） |

---

## 11. 外部研究源

| 源 | 用途 |
|---|---|
| `AlphaPrism-dev/prism-research`（~250★） | MWF ObjMsg/ParamMap/Param 布局；Param::Type 枚举；UIPC 模拟器 OSAL 缺口；BL 镜头命令；**真机 PTP 控制验证**（ILCE-6400）；PC-Remote 端点；现成客户端代码 |
| `argallo/sony-camera-android` | 可用的 Android 有线 Sony PTP；`resetDevice()` = 0x21/0x64 + 0x21/0x66 + CLEAR_HALT + drain + 500ms |
| `frank26080115/alpha-fairy` | PTP/IP 操作码；`0x9209` 解码器；README「断连需重启」是**它自己的客户端缺陷**，不是相机限制 |
| `darthnut/a7rv-firmware-analysis` | a7R V 焦点包围内部 |
| `ArcaneLantern/a7iii-open-gate-test` | A7 III RAM-mod 工作流 |
| `PCIEARIA/A6400-Extra-Menu` / `chanhf/sony-a7c-menu-touch-2.03` | 同族 RAM-only 菜单/LUT mod |
| `751K/sony-a7m5-looks` | SR2SubIFD 解密 + α7 V FL2/FL3 标签 |
| `ma1co/fwtool.py`（commit `cdba742b`） | 固件解包参考解析器 |
| `masterflai/pmca-re-reloaded` v1.18.2 | `pmca-console.exe`（Rust） |
| `ma1co/Sony-PMCA-RE` | 协议参考库 + 密钥导入 |
| **Camera Control PTP 2 Reference**（SDK v2.02 内） | **官方协议文档，明确列出 ILCE-7RM3**；`0xD215`/`0xFFFFC001`/`0xD2C7`/`0xD2D7-D8` 来源 |
| PixelCake 指南 | 相机设置：连接→遥控拍摄设置→静态影像保存目的地 = 仅电脑/两者 |

**网页只走 ego-browser**（`page.goto` github → `page.fetch` raw.githubusercontent.com / api.github.com），不用 WebSearch。

---

## 12. 附录：关键常量速查

### 12.1 LUT

```
网格：5×9×9 = 405 点
Y：0, 64, 128, 192, 256
Cb/Cr：-128..+128 步长 32
字：((Y&0x7F)<<16)|((Cb&0x7F)<<8)|(Cr&0x7F)，有符号 7 位 [-64,+63]
bank = ((y&1)<<2)|((cb&1)<<1)|(cr&1)
bank 偏移：0, 0x12C, 0x21C, 0x30C, 0x3CC, 0x494, 0x534, 0x5D4, 0x654
bank 长度：300, 240, 240, 192, 200, 160, 160, 128
总计：1620 B = 0x654
基址：0xF3000000 / 0xF3100000
门控：base+0x15d40
pack((-64,63,-1)) == 0x403F7F
```

### 12.2 PTP

```
OpenSession 0x1002（0x201E = 已开也算成功）
GetDeviceInfo 0x1001（必须！）
SDIO 0x9201 / 0x9202
SetControlDeviceB 0x9207
GetAllDevicePropData 0x9209（66 属性）
SetContentsTransferMode 0x9212（a7R3 不支持）
GetObjectInfo 0x1008 / GetObject 0x1009
固定句柄 0xFFFFC001（下载）/ 0xFFFFC002（liveview）
步进 0xD2D1（int16，正=远）
MF 0xD2D2（{2,0}=开 / {1,0}=关）
S1 0xD2C1 / S2 0xD2C2 / 单拍 0xD2C7
步进按钮 0xD2D7 / 0xD2D8
保存目的地 0xD222
Shooting File Info 0xD215（bit 0x8000 = 可取）
事件：ObjectAdded 0xC201 / PropertyChanged 0xC203
```

### 12.3 MWF

```
cateId 0x610c
msgId 0x15（SetProp）/ 0x14（Control）
Param：0x1000 = prop/code，0x1001 = value
Param::Type：bool 1, char 2, int8 3, uint8 4, int16 5, uint16 6, int32 7, uint32 8, pointer 9
ObjMsg：[0]=body ptr, [4]=vtable
ObjMsgBody：[4]=cateId, [8]=msgId, [0xC]=ParamMap
ParamMap node：[0]=id, [4]=Param*
Param：[0]=value, [4]=vtable
```

### 12.4 触控

```
ViewSystem+0x14 回调桥
事件 0x11013008（arg 0x17 = 24 B _InfraInputEvent，source 0x11013001）
ViewMenu 0xAA（640×480，7 标签 91px 宽 / 86px 间距）
ViewFn 0x44 / IroiroCon 0x60 / View 0xFFC
ViewSinglePb 0xAF / ViewZoomPb 0xD3（ID 211）
m_contType：5 = JPEG / 15 = RAW
捏合阈值：64*span2 >= 81*baseline2（1.125×）/ 81*span2 <= 64*baseline2（0.889×）
min_span 24 px → 576；128 ms 节流
放大表 18 步：100,110,120,130,150,170,200,230,270,310,350,400,460,510,580,640,720,800 %
事件 0x130d3003（缩小）/ 0x130d3004（放大）
分发 libObj+0x8326c9
```

### 12.5 分区

```
nflasha2  /setting  vfat sync 20 MB
nflasha10 /tmp=/etc vfat sync 12 MB
nflasha15 /usr      ext2 ro   300 MB（fs 内 204801 块 × 1024 = 209,716,224 B）
nflasha3  /system   vfat      48 MB
nflasha7  /rootfs   ext2      8 MB
nflasha11 /log      vfat      500 MB
nflasha12 /cert     vfat      40 MB
nflasha18 /lens     vfat      20 MB
```

---

## 13. 文档索引

| 文档 | 内容 |
|---|---|
| `HANDOFF_S0B_2026-12-11.md`（503 行） | S0b → 菜单 → 自定义导入 → 景深 → /usr 修复 → 持久化 → 扫描线 |
| `HANDOFF_LUT_2026-12-11.md`（96 行） | S0/S0b 定义、bank 布局、tint6 相机状态 |
| `HANDOFF_FOR_CLAUDE.md` | 项目总纲、红线、固件解包、工具链 |
| `HANDOFF_FOR_DEEPSEEK.md` | 菜单替换、设置表（456 设置）、svc 工具 |
| `src/a7r3-experiment-diary/`（4 卷 + 合订本 2287 行） | 18 天完整实验日记 |
| `dumps/deploy/PLAN.md` | 持久化部署计划 |
| `dumps/deploy/HANDOFF_2026-12-08.md` / `-08b.md` / `-09_FULL.md` | 部署三轮详细记录 |
| `dumps/s1/V7_ON_CAMERA.md` | v7 页面真机首测 |
| `tools/svc/NOTES.md` | svc 假设与开放问题 |
| 各模块 `README.md` | 架构、构建、验收数据 |

---

*本文档由 Qoder 汇总 Claude / DeepSeek / Qoder 三轮会话的全部交接文档、实验日记、部署记录和记忆文件生成。*
