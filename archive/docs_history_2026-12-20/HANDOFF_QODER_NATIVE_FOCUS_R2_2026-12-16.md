# Qoder R2 移交 · 原生焦点战役（能力全量门破解 + Linux 侧裁决）· 2026-12-16 晚

WSL 本地模拟器全程，未连接相机。续接 [HANDOFF_QODER_NATIVE_FOCUS_2026-12-16.md](HANDOFF_QODER_NATIVE_FOCUS_2026-12-16.md)。工作区 `C:\Codex document\a7r3_fw_v310`。

## 先看结论

1. **破解了阻止 2 代协议启动的那道门**：av-cam 函数 `0x6388a9b8` 要求镜头能力声明 **0x41..0x4A 十个命令全部支持**，缺任何一个即置降级标志。你方探针只声明了 41/43/44 + 49/4A（缺 0x42/45/46/47/48），所以全量检查必败。修正为 `r[9]=0xFF, r[10]=0x03` 后：门标志（VA 0x64659232）全程 0，且固件开始发送新的 2 代记录 **0x41/0x44**（此前从未出现）。
2. **但 0x41/0x44 不是焦点命令**：经两次独立运行的数值对比，0x44 的载荷值 = 时间戳字节（两轮差恒等于时间偏移），0x41 是捕获周期开关（60/61 成对围绕每次拍摄）。焦点记录 0x43/0x49/0x4A 至今从未出现在总线上。
3. **Linux 侧裁决（本步关键证据）**：用 ASLR 免疫的 QEMU 插件（页内偏移+首指令字节指纹）在**完整原生 5 帧流程**中监视七个焦点驱动候选函数——**全部零执行**；同场金丝雀 `GetPhyKeyStatus` 高频命中、`InCBCap`（快门回调）命中，证明监视器有效。即：**机内 UI 进程从未调用这些焦点驱动路径**。焦点请求死在 Linux 侧更上游（或候选函数识别错误）。
4. 原生光路（RTOS→BL UART→马达）仍未跑通，虚拟镜头位置恒 6000。回程偏差不可测（无原生运动，**不是**按键桥时代那个 −49/−45 的复测）。
5. 全程未动正式版 fcc4d252、未动正式菜单源码（诊断件在独立目录/独立输入集，见 §6）。按键桥完全关闭（无 -plugin keys、无 keys.fifo；本轮的 -plugin 均为只读观测插件）。

## 1. 能力全量门（新证据链）

- 反汇编 av-cam `0x6388a9b8`：`movs r0,#0x41; bl supports(); cbnz → 失败路径` 逐个检查 0x41..0x4A。
- 失败路径置字节 1 @ VA **0x64659232**（物理 0x04659232），调用 `0x63d03da6(r0=6,r1=0xe,flag)`；全通过路径写 0 @ VA 0x64659234。
- `supports()`（`0x63d05cdc`→`0x6388722c`）位图布局：基址 = 记录01应答 payload[1]，`byte=(id-1)>>3`，`bit=(id-1)&7`。故 0x41..0x48 全在 `r[9]`（探针的 0x0D 只含 0x41/43/44），0x49/0x4A 在 `r[10]`。
- 修复：native_probe 块 `r[9]=0xff; r[10]=0x03`。验证：fx61/62/64 全程轮询 `xp /1xb 0x04659232 = 00`。
- 协议表（av-cam 0x115ef8e，93 组 id/tx/rx）复核：0x41=4/4、0x43=12/8、0x44=4/4、0x49=8/4、0x4A=12/8；0x13(19)=2/33（拍摄请求）。

## 2. 新增线上记录的真实语义（防止把猜测当事实）

- 记录 0x41：载荷 `60 00 00`/`61 00 00` 成对出现在每次 CAPTURE（19 03）前后 → 捕获周期握手。rx 4B，模型回零，固件未表现出依赖其内容的异常。
- 记录 0x44：载荷 `01/02/04 XX 00`，XX 跨两轮运行呈"时间戳字节"（fx61 序列 3b,4b,59,d5,e5,75… vs fx62 36,46,60,ea,02,7e…，差值固定于时间偏移）。**不是位置**。
- P1 假设（对 41/42/44/45-48 回显 ack）已实测：记录计数与流程无任何变化（fx61 vs fx62），故该假设不成立也不再保留驱动含义；回显代码留存但仅为协议回包，不驱动马达。

## 3. Linux 侧裁决与工具（本轮核心交付）

### 3.1 ASLR 问题与解法

- libObj 基址每次启动随机（实测 0x5d33000/0x5f03000/0x592b000/…）；`EXTRA=norandmaps` 未生效（内核 3.0.27；内核命令行日志被截断在 1036 字符，无法确认 token 是否进入 append；未继续深究）。
- 解法：QEMU 插件按 **页内偏移 + TB 首指令 4 字节指纹** 匹配（函数入口页内偏移与 ASLR 无关）。canary 验证：`GetPhyKeyStatus`（libObj 0x84b700, sig 0x43f0e92d）在布防后每约 100 ms 命中；av-cam 帧校验器 canary 也已命中过一次路径。
- 插件：`review_20261216/qoder_focus_watch2.c` → `~/emu/rm3lab/build/qoder_focus_watch2.so`；只读观测，零 guest 写入；用法 `QODER_PLUGIN=...so` 经 `qoder_focus.sh` 注入 `-plugin`。
- TB 调试插件 `qoder_tbdbg.c`（打印目标页偏移的 TB 首字节，用于核对指纹假设）。

### 3.2 裁决结果（fx64→fx67→fx68 三轮一致）

| 观测点 | 指纹 | 结果 |
|---|---|---|
| ActionExeFocusDrive 0x162 体 (0x43e14c) | b094b5b0 | **0 命中** |
| 同族 0x166 体 (0x43df2c) | b089b590 | **0 命中** |
| SeqSyncFocusDrive (0x9ef028) | 47f0e92d | **0 命中** |
| Liro 处理 (0xa7ea90) | af00b5f8 | **0 命中** |
| InCBdirect (0x3c30a8) / InCBconvert (0x3c31b0) / InCreateEv (0x3c031e) / InPushFilter (0x3c1ac4) | — | **0 命中（识别错误，见下）** |
| InCBCap (0x3c26fc) | 47f0e92d | **命中**（快门事件回调，证明匹配器有效） |
| CanaryGPS (0x84b700) | 43f0e92d | **高频命中** |

**结论与边界**：焦点驱动候选函数在含 FAR/NEAR 按键注入的完整流程中从未执行 → Linux 侧未走到它们。`cb_direct/cb_convert/createEvent/pushFilterEvent` 的名字映射有误（连快门流程都零执行，不可能是通用管道），**不要沿用**。真实输入路径待定位：建议下轮在 InfraInput OSAL 消费侧做写→读追踪（例如对交付的 16 字节消息槽做插件读监视），沿 `0x1c000009/0a` 的消费链走。

## 4. 触发可靠性（仿真缺陷，正式版不受影响）

- fx55：正式版"连续 2 次 rc==0"规则在仿真中会漏检（按压只产生 1 个 0 样本）。
- fx60：单样本规则被布防后噪声零值骗到（假触发射前）。
- 最终诊断方案：**布防后固定 5 s 定时启动**（drive_focus 在 dofam 后立即按 spc，中心帧落在延时窗内）。仅替换触发源，BREQ/legs/keys 全为原样，诊断件独立目录、明确标注。
- `GetPhyKeyStatus` 的 rc 在仿真中呈指针样噪声（0x12407bbc/0x00359cf0/…，偶发 0），不可作为精确物理触发证据（与 fx51 结论一致）。

## 5. 任务清单对账

| 项 | 状态 |
|---|---|
| 原厂固件识别虚拟镜头 | 部分（握手+周期交换+能力门通过；05/06/07/08 应答仍为空载荷） |
| 完全关闭按键桥 | 是（本轮全部 native 输入；-plugin 均为只读观测） |
| 固件实际发出可验证的对焦驱动命令 | **否**（0x43/0x49/0x4A 从未出现；0x41/0x44 已证伪为时间戳/捕获握手） |
| 虚拟镜头依原生命令运动 | 否（位置恒 6000） |
| 包围五张拍摄 | 是（诊断触发下 fx61/62/64/67/68 均 5 JPEG、dofend 0/0/5） |
| 五张焦点变化 | 否（同一位置） |
| 回程偏差测量 | **不可测**（无原生运动） |
| MkOpenEndCallback 500 ms | fx54 RTOS dump 3 次；写卡不受阻；未修（与本轮主线无关，保留） |
| 按键桥时代 −49/−45 | 属高层模拟自身误差；与原生无关，不得引用 |

## 6. 复现与文件

### 环境（沿旧）

WSL Ubuntu a7r3；`~/a7r3proj`→本项目；QEMU 树 `~/sony-a6400-qemu-11.1.3`；构建 `~/emu/rm3lab/build/qemu-system-arm`。

### 本轮资产

| 路径 | 说明 |
|---|---|
| `hw/misc/cxd90045_lens.c`（树内，已合入 lens_rm3.patch+fx54 delta+本轮三处） | 记录协议模型；RM3_NATIVE_PROBE：r9=0xFF,r10=0x03；P1 回显（保留无驱动含义）；RM3_CYCLIC 已禁用 |
| `hw/arm/sony_a6400.c`（树内） | cal-nor written[] 修复 + [calw]/[calr]/[u1w] 日志（RM3_LENSLOG 门控；calr 窗口 0x440-0xA80 上限 4000） |
| `review_20261216/qoder_focus.sh` | 自建 lab 运行器（rm3lab 构建；QODER_PLUGIN 注入；EXTRA=norandmaps 尝试线已留下但无效） |
| `review_20261216/qoder_run_native.py / qoder_run_native2.py` | 全流程驱动 + 门标志轮询（phys 0x04659232/34） |
| `review_20261216/qoder_probe_base.py` | 菜单驱动→lobase 发现（注意：db_ii 是单例数据指针；基址=GetPhyKeyStatus 指针-0x84b700） |
| `review_20261216/qoder_focus_watch2.c` / `.so` | ASLR 免疫指纹插件（含 canary 与输入链观测点） |
| `review_20261216/qoder_tbdbg.c` | TB 首字节调试插件 |
| `build/fx-src/`（诊断菜单副本）+ `build/fxmenu3/` + `~/emu/inputs-fxdiag3/` | 5 s 定时触发诊断模块（sha256 c20b32…）；**正式 src 未动** |
| run fx55/59a–68 | 全部保留（fx57a/58a/59b/60/65/66 为调试轮） |

### 最短复现

~~~bash
cd ~/a7r3proj
# 构建（改 lens/sony_a6400 后）
cd ~/sony-a6400-qemu-11.1.3/build && ninja libsystem_arm.a.p/hw_misc_cxd90045_lens.c.o
python3 ~/a7r3proj/review_20261216/build_lab.py
# 跑一轮原生（诊断触发模块 + 插件；fx 编号必须新）
cd ~/a7r3proj
FX_INPUTS=inputs-fxdiag3 python3 review_20261216/qoder_run_native2.py fx69 0
# 判读
grep -aE "FXPC|CAPTURE_REQ|BLREC 4[13a9]|dofend" ~/emu/run-fx69/run.out ~/emu/run-fx69/serial.log | tail -30
~~~

### 已知坑

- 同一 fx 名目录已存在会失败；每轮新编号。
- `qemu_plugin_get_time` 在本 fork 插件 API 不存在（用主机时钟）。
- `mem_io_pc` 是主机 PC；插件 `insn_data` 可用于指纹。
- 拖尾 relay 只有 14 行；长日志以 run.out 为准。相机侧 busybox 与 trace 限制同旧文档。

## 7. 给下一轮的定位建议（按优先级）

1. **找 BELL/输入真实路径**：在 InfraInput OSAL 消费侧（队列 0x007a0020 的接收者）做消息槽读监视插件，确认 0x1c000009/0a 被谁取走、转换为何种事件；比猜函数名可靠。
2. **换角度看"是否被拒"**：监视 RTOS 侧共享内存里 FocusDrive 请求区（Linux→RTOS 命令块）的写入。若从未写→纯 Linux 门；若写了但 RTOS 不回 BL→回来填 05/06/07/08 载荷。
3. 只有确认机身发到 BL 之后，才按记录表实现 0x43/0x49/0x4A 的运动语义并测回程（记录表长度已核实：0x43 tx12/rx8、0x49 tx8/rx4、0x4A tx12/rx8）。
4. MkOpenEndCallback 500 ms 与本主线独立，不要在焦点链里混改。

## 8. 红线遵守

- 未连接/操作/刷写实体相机。
- 正式景深包围版 fcc4d252 未改动；正式菜单 src 未改动；所有诊断改动在 `build/fx-src`、`review_20261216/` 与 QEMU 树。
- 未通过按键桥/直接改镜头位置/强制归零/伪造返回值冒充原生驱动；本轮所有"新记录"仅按证据解读并已注明证伪项。
