# 移交：A7R III V3.10 QEMU 原生对焦战役 R3（2026-12-17 凌晨）

> 前置文档：`HANDOFF_QODER_NATIVE_FOCUS_R2_2026-12-16.md`（R2 结论仍有效部分见文末对账）。
> 本轮任务：按用户指令「把 OSAL 消费侧盯起来，查清 FAR/NEAR 键被谁取走后链路断在哪」。
> 全程仅本地 QEMU 仿真，**实体相机未连接、未操作、未刷写**；正式固件（fcc4d252）未动。

---

## 1. 本轮已证实结论（每条都有观测证据）

### 1.1 输入注入途径与真实 BLE 栈同位一致（静态反汇编，硬证据）
- `libBTUtils.so: BTUtils_::InfraInputUtil::SendEvtToInput(uint key,int,int)` @file 0x3220：
  先查实例内 {key→映射值} 注册表（未注册**静默丢弃**）；命中后
  `osal_valloc_msg_wait(0x007a0020,&m,16,1)` → `m[0]=映射值(事件ID), m[2]/m[3]=参数, m[-1]=tag` → `osal_snd_msg(0x007a0020,m)`。
- 我们诊断模块 `db_key()` 的注入布局与之逐字段一致（同队列、同 16B 槽、m[0]=最终事件ID）。
- 键名注册表（数据，0x1292a84 起，code→名串）：`0x1c000009=KEY_BLUETOOTH_LOWENERGY_FAR`、`0x0a=NEAR`、`0x0b=AFON`、`0x0c=CUSTOM`、`0x04=HALF_SHUTTER`、`0x05=SHUTTER`、`0x07=TELE`、`0x08=WIDE`。
- 中央输入队列 0x7a0020 至少有 12 个 infra 库作发送方（BTUtils/InfraBluetoothLowEnergy/InfraRemote/NetRemote/Hdmi/UsbControl/mprctrl/libObj×31 处字面量…）。
- libObj 全量 dynsym 已导出：`build/libobj_syms.json`（1895 个函数）；InputService 区 0x3bfb00–0x3c4f80 已建表。

### 1.2 NEAR 键被正常消费（不是查表即弃）——全库 new-TB 差分（fx78 vs fx79）
- 方法：fxmenu4 把 diag 模块 leg 键 NEAR→S2（单变量，sha 6300d649），fx78=原版对照（c20b32）。
  插件 watch7（锁前缓冲全量 TB + 锁后持续记录），运行内采样插件时钟写入 MARKERS。
- 结果：**NEAR 按下 +0ms 起出现全新代码路径**（0x3c1210 容器小函数群；+32/33ms UI 布局/颜色首绘 0x7605a8/0x77aa76/0x7a14c0；+142ms InfraInput::GetEventStatus+0x8c；+1393 forceReleaseTp；+2356 SetKeyRepeatReset）；
  **S2 在同一代码点零新翻译**（快门路径全热）。
- 解读：键事件进入 UI/按键重复机制（“按住可重复驱动”的真机特性与 repeat 机制吻合），且伴随疑似 OSD/放大镜类首绘。

### 1.3 但焦点请求从未产生（三重负证据）
- 焦点候选函数**零执行**：av-cam FxDrive162 体(0x43e14c)/FxDrive166 体(0x43df2c)、SeqSyncFocusDrive(0x9ef028)、Liro(0xa7ea90) —— fx77/78/79 RTB 全程无该体执行（同区零星命中都在开机/无关时段）。
- 镜头线 BL 记录 `0x43/0x49/0x4A` 在 fx77/78/79 全为 0（仅 0x41/0x44 握手）。
- 结论方向：断点在「libObj 事件动作分发 → 相机控制（Mpr/RTOS）」之间。

### 1.4 执行图（fx88，watch8 指纹执行计数，33 入口，单轮 21062 条 EXEC）
热路径（有执行）：`callback_lens_dial_signed_speed` **409**（leg 窗前全程 ~10Hz 周期流）、`callback_convert_cap` 3355、`InfraInput::GetEventStatus` 1430、`getInputEventStatus(ParamList)` 5722、`II 提交包装`(0x84ab28) 379、`SetEventKeyList` 40、`callback_panel` 391、`callback_mode_dial` 35、`InputService::activate` 5。
**全零（证明不在任何热路径，代号作废）**：`createEvent`、`snd_InfraInputEvent_to_InputServant`、`callback_convert`、`callback_direct`、`pushFilterEvent`、`reloadTimer_MSS_UI`、`callback_um_zoom`。
- 关键负结果：NEAR 按下 ±窗口内**没有任何上表入口出现独特执行**；dial 流是恒定零增量背景，NEAR 不注入 dial 事件。
- 仍成立：fx78 中 NEAR 确有独特首绘/容器动作（跨轮 RSP 干扰会改变 UI 相位，注意区分）。

### 1.5 gdbstub 装置的定性与坑（全部实测）
- QEMU 支持 `-gdb tcp::PORT`；**不支持 QStartNoAckMode**（保持 ACK）。
- **Z0 软断点是哑桩**：装点回 OK 但金丝雀 GetPhyKeyStatus 在核 01/02 均零触发 → 断点机制放弃。
- **Z3 数据监视点可用但只在“当前选中核”的地址上下文生效**：必须先 `Hg<tid>`；且 `Hg` 后 `c` 只恢复该核 → 必须 `Hc-1` 再 `c`（否则 guest 冻结，fx86 实证）。
- 数据监视点在同一 ldr 上会重复再触发 → 命中后必须 `z3删点 → s 单步 → Z3加点 → c`。
- 单读者命令引擎（请求队列）是必须的；双读者会把回复吞掉（fx82 教训）。
- 可用产物：`review_20261216/qoder_rsp_run.py`（引擎 v5：枚举线程/切核/监视点/BP/事件转储/采样 MARKERS）。

### 1.6 工具链与运行方法学
- zig 0.17.1 曾丢失，已重装 `~/tools/zig-x86_64-linux-0.17.1`；**fxmenu3 位级可复现**：
  `build_ui_artifacts.py --zig ~/tools/…/zig --fw-root ~/a7r3proj/dumps/emu/diagbuild/fwroot --define A7_DOF_BRACKET --define A7_LUT_MENU --define LB_RESIDENT --define LB_WATCH`（产物 sha c20b3208…）。
- fxmenu4（leg键 NEAR→S2，单变量）sha 6300d649，inputs-fxdiag4；fxmenu5（+`A7_DOF_DKPTR`：db_key 打印 `dkp <msgptr> <key> <state>`，FAR/NEAR 首按前 nanosleep 1.5s）sha 5ceb4ace，inputs-fxdiag5。
- **/tmp 在 wsl.exe 会话间不持久**（会话结束即失）→ 标志/中间文件一律写 `~/emu/run-*/` 或 Windows 工作区。
- 驱动布防按 guest 内核时间戳 ≥10s（墙钟会早发被吞）；arm 检测兼容 tick 跳过的 `dofsh` 兜底；S2 换键轮 leg=先见 05 释放再下一次 05 按下。
- watch 插件谱系：watch5(全库NTB)→watch6(+RTB av-cam 固定基址 0x635c6000)→watch7(锁前缓冲)→**watch8(入口执行计数，页偏移+首4B指纹，无条件注册——锁后注册会漏掉锁前已翻译的 TB，fx87 教训)**。

---

## 2. 进行中：fx89（UI 侧消息读监视）
- 配置：inputs-fxdiag5 + watch8+watch7 + Z3 双核（01/02）+ Hc-1 修复；gdb 1244。
- 目的：fxdiag5 在 FAR/NEAR 首按前 1.5s 缓冲里会打 `dkp <msgptr>`，引擎对每个新指针在双核上装读监视点——抓到 **UI 进程读 m[0] 的首读者 PC**（fx81 首轮抓到的 0x3cf22104 实为 RTOS 核同数值地址的巧合读，因为当时只装了选中核）。
- 判读入口：`~/emu/run-fx89/RSHITS.txt`（HIT@ 带 pc/lr/r0-r2/code=转储）、`~/emu/logs-fx89.out`、MARKERS.txt；命中代码用 `build/fp_match.py <hex> [pc]` 对全固件库+im.elf 做归属匹配（dump 布局：pc-16 起 48B，核心段在偏移 16）。
- 若命中在 libObj：PC−lobby 得 file off，`build/rs_hits.py fx89` 可直接出函数标签，然后静态解剖该函数找事件ID 分支与丢弃条件。

### fx89 已完成的判读（2026-12-17 凌晨）
- 4 个 dkp 槽（0x43173ec/0x43187cc/0x431876c/0x431862c）均已在核 01/02 装 Z3 成功（全 OK）。
- 共 13 次命中，**全部为同一痕迹**：`T05thread:02;rwatch:43187cc; pc=3cf22104 lr=69f6da07 r0=b0b2bc06 r1=cc873104`，与 fx81/fx83 的 0x3cf22104 完全同签名（跨 4 次不同 ASLR 启动不变，r0/lr 恒定，r1 不随槽地址变化）→ 判定为**不可归因的停点伪迹**（该 pc 在 thread:02 上下文的代码转储读取失败=未映射），**不是 UI 消费者**。
- 步进越过已把重触发从 1797 次压到 13 次（修复有效，残余为伪迹采样）。
- watch8 执行图在 fx89 复现（3c15c0 9082 / 3c4818 6415 / 3c26fc 4487 / 84c764 1751 / 3c1f92… 一致）。
- **结论：Z3 路线对该 gdbstub 无法给出可信的"UI 首读者"**。后续若还要找消费者，建议改走插件侧（例如在 USeq/消息派发函数内部按 TB 记录入参寄存器，需 REGS 变体 exec-cb 能力验证），或直接推进 §3 第 2 条（镜头 07 状态门控假设）——后者性价比更高。

---

## 3. 剩余路线（按优先级）
1. **判读 fx89**：UI 首读者 PC → 分发函数 → 动作表 → 找到 FAR/NEAR 的动作出口与丢弃判据。
2. **镜头状态门假设**（新，基于 1.3 与真机差异）：真机同键可驱马达、仿真不可 → 差异点仅剩镜头侧。检查固件对 07（LENS 状态，35B 载荷）中 +0x2b/+0x2c 等字段的使用（R2 已证固件读它们并与 0x8036/37/38 比较），确认我们的镜头模型 07 载荷是否使“焦点驱动可用”状态为假。若属门控，按真实镜头语义补 07/08 载荷，而不是伪造返回值。
3. 在（1）确认的动作出口上继续用 Z3/执行计数下钻到 BL 记录发送点；**只有确认机身真正发出后**，才按记录表实现 0x43/0x49/0x4A 运动语义并测回程（≥3 轮）。回程偏差在原生运动出现前**不可测**（不得引用桥时代 -49/-45）。
4. MkOpenEndCallback 500ms 与主线独立，勿混改。

## 4. 与 R2 对账（重要修订）
- R2「InCBCap 是快门事件回调、输入表直调」→ 本轮修正：真名 `callback_convert_cap` 且**全程热**（3355 次）；`createEvent/pushFilterEvent/servant/convert/direct` 全零 = 确定不在热路径。
- R2「FAR/NEAR 死在输入转换/状态门（更上游）」→ 本轮细化：**NEAR 事件确已被消费并进入 UI/重复键机制（fx78 差分）**；断点在动作分发→相机控制段，且不排除镜头状态门控（第 3 节第 2 条）。
- 回程偏差、43/49/4A 零、能力门通过（0x64659232 全程 0）等 R2 结论不变。

## 5. 关键运行史（全部保留于 ~/emu/run-*）
fx73 区间普查（否定了两区间假设）| fx74 全库NTB首跑 | fx75 S2换键 | fx76 锁太晚教训 | fx77 三路并行/RTB 首图 | **fx78/79 干净差分对** | fx80 初版RSP失败（VM停死） | fx81 Z3 首通（重触发坑） | fx82 双读者竞态 | fx83 合体+单步坑 | fx84 Z0 哑桩证实 | fx85 线程枚举发现 | fx86 Hg 冻结坑 | fx87 锁后注册坑 | **fx88 执行图** | fx89 进行中。

## 6. 红线遵守
实体相机零接触；正式 fcc4d252 未动；诊断件独立目录且明确标注（fx-src 副本 + fxmenu3/4/5 + inputs-fxdiag3/4/5）；未做任何伪造返回值/按键桥/强改位置；结论均附观测来源（run 名/文件/地址）。
