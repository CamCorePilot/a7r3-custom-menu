# HANDOFF — BASALT 原生对焦（R9 后续）会话交接

日期：2026-12-17（R28 起会话，实验 fx179–fx185）
前置：HANDOFF_QODER_NATIVE_FOCUS_R9_2026-12-17.md、HANDOFF_FOR_CODEX_DECISION_2026-12-17.md
合规：全程仅本地 WSL/QEMU；实体相机零接触；正式固件 fcc4d252 与正式景深包围程序未动；按键桥全程关闭；未调用云端/付费服务。

## 一、本阶段核心结论

1. 【受控因果实验】**总线 record 0x08 的应答是属性 0xC06A（uc_FocusActuatorType）取值的唯一关键数据源**。三重对照：
   - fx184（基线，无哨兵）：record 8 应答（除 id 外全零）→ 启动期 0x2285×3 → ms75981 更新事件 → **0x2287**；0x1d 记录 ×15，镜头 6000→6012。
   - fx183（仅 RM3_SENTSEL=8，record 8 应答注入哨兵垃圾）：**0x2286**（无 0x2285→0x2287 更新事件）；GATEHIT 清位后 L43 成功，但 **0x1d BLREC=0**（垃圾数据抑制对焦驱动管线）。
   - fx185（仅 RM3_SENTSEL=9，record 9 哨兵垃圾）：与基线完全一致 — 0x2285×3→0x2287×1，0x1d×12，pos 6000→6008。哨兵 record 9 无害。
   → 结合 fx182（全哨兵 7/8/9/3f = fx183 同结果）：改变 0xC06A 与抑制 0x1d 的因子都锁定在 record 0x08。
2. 【R9 静态分析 + 本轮动态实证】2623 置位语义：基线解析 record 8 得 0x2285（bit29+bit31 区段），随后更新事件给出 0x2287 → factor 2623（bit31）置位 → 0xc1f218(0x346) 门拒绝 0x650a（0xA000）。哨兵垃圾使解析得 0x2286（bit29+bit30）→ **2623 不置位**（word81 掩码 0xA0000000 只含 bit29/bit31），门自然通过 —— 与 R9「清 bit31 → 0x650a 放行」结论互证。
3. 【待验证推断】精确字段映射（record 8 哪些字节被 libObj 解析器读为 raw 0/1/其它）仍未定位。R9 静态线索 libObj 0xa262f6/0xa2d2d4（raw 0→0x2285 / 1→0x2286）与本轮「全零应答→0x2285、垃圾→0x2286」方向一致，但**禁止盲填协议字段**（R9 规则），需 RE libObj 解析器后再动 lens.c。
4. 【动态实证】watch32 插件本身对总线无侵入（fx184 用 watch32 完整复现基线）；fx182/fx183 缺 0x1d 系哨兵垃圾数据所致，非探针副作用。

## 二、本阶段修改清单（lens.c，全部环境门控、默认关闭）

文件：~/sony-a6400-qemu-11.1.3/hw/misc/cxd90045_lens.c（备份：.r9base、.r10base、.r10fx=SENTSEL 补丁前）
- **RM3_LENSCAP**：lenslog 行数上限可配（默认 12000；fx179 教训：启动 spam 耗尽上限后 0x1d 到行 219873 才可见）。
- **RM3_FOCUSLOG=1**：无上限 `[focuslog] <sec.msec> 1D d1= d2= pos= tgt= mv=` 诊断通道（stderr→run.out）。
- **RM3_SENTSEL=<id>**：仅对指定 record（限 7/8/9/0x3f）注入哨兵垃圾应答；helper `lens_sent_sel()` 在 lens_send_bl_reply 前判定，条件 `(getenv("RM3_SENTINEL")||lens_sent_sel(id)) && (id==7||8||9||0x3f)`。
- 编译流程（改 lens.c 后必须执行并检查退出码）：`cd ~/sony-a6400-qemu-11.1.3/build && ninja libsystem_arm.a.p/hw_misc_cxd90045_lens.c.o && python3 ~/emu/r10_link.py`。本轮 SENTSEL 补丁已按此流程编译链接（rc=0），二进制 ~/emu/rm3lab/build/qemu-system-arm sha256 前 16 位 `e0496271b26ba61a`（fx182–fx185 实测使用）。

## 三、实验号与日志（全部 rc=0 自然结束，进程已清空）

| 实验 | 配置 | 关键结果 | 日志 |
|---|---|---|---|
| fx179 | watch29+clear=1，旧 lenslog | lenslog 12000 上限被启动 spam 耗尽；0x1d 在行 219873 才到；pos 6000→6002 | ~/emu/run-fx179/run.out |
| fx181 | watch29+clear=1+RM3_FOCUSLOG=1 | 7×`d1=1 d2=11296` 移动 6000→6006（每次 ~1ms 到位）+6×`d1=0` 空操作 | ~/emu/run-fx181/run.out |
| fx182 | watch32+clear=1+RM3_SENTINEL=1（全哨兵） | WRAP 0xC06A=**0x2286**；0x2285→0x2287 更新事件消失；GATEHIT×24 清、L43 成功；**0x1d BLREC=0** | ~/emu/run-fx182/run.out |
| fx183 | watch32+clear=1+RM3_SENTSEL=8 | 与 fx182 完全相同 → record 0x08 是关键数据源 | ~/emu/run-fx183/run.out |
| fx184 | watch32+clear=1 无哨兵（对照） | 完整复现基线：0x2285×3(ms31954/50973)→0x2287@ms75981；0x1d×15；focuslog 27 行（12×+1 移动 6000→6012 + 3×d1=0） | ~/emu/run-fx184/run.out |
| fx185 | watch32+clear=1+RM3_SENTSEL=9 | 与基线一致：0x2285×3→0x2287×1；0x1d×12；pos 6000→6008 → 哨兵 record 9 无害，record 8 唯一性成立 | ~/emu/run-fx185/run.out |

注：fx179–fx185 均带 QODER_2623_CLEAR=1（诊断清位）；启动模板 `cd ~/a7r3proj && setsid nohup env FX_INPUTS=inputs-fxdmf14 QODER_2623_CLEAR=1 QODER_PLUGIN=/home/a7r3/emu/rm3lab/build/watch32.so [RM3_*] python3 review_20261216/boot10.py fxNNN > ~/emu/fxNNN_driver.log 2>&1 < /dev/null & disown`，每轮真实约 4-5 分钟 rc=0。BLREC 格式 `BLREC <ms> <id> <bytes>`（id 第 3 列）；focuslog grep 勿假设 `] 1D` 相邻。

## 四、0x1D 总线语义验证状态（P4）

- 已证实（fx181/fx184/fx185）：固件在对焦序列中连发 0x1d，payload `01 00 20 2c`（移动中）与全零（停止）；lens.c 按 d1=int16 相对步数、d2=0x2C20（运动中）/0（停止）处理后镜头位置单调前进 6000→6006/6008/6012，每次 ~1ms 到位；随后出现 d1=0 空操作帧。
- 未证实：d2=0x2C20 的确切含义（速度/其它）；**负 delta（回程方向）从未被观测**——输入序列 inputs-fxdmf14 只产生单向驱动；固件是否读取位置闭环（r[1]=moving 及 cyclic status）未验证，且 lens.c 行 ~430 的 cyclic 门控为 `if (false && ...)`，**0x41 周期反馈在代码中被禁用**。

## 五、景深包围六项记录（按 HANDOFF_DOF_FINAL_2026-12-15.md 流程）

**未在无干预条件下执行**：P2 未源头修复——无干预冷启动时 uc_FocusActuatorType=0x2287 → factor 2623=1 → 0x650a/FOCUS_DRIVE_CMD 全被拒（R9 三重验证 19/19 0xA000），原生 NEAR/FAR 命令无法驱动虚拟镜头。按要求不写 0：

| 项目 | 结果 |
|---|---|
| 初始位置 | 不可测（P2 阻塞，无干预下镜头不动） |
| 每次位移 | 不可测 |
| 实际成片 / 数据库记录 | 不可测 |
| 回程终点 | 不可测 |
| 回程偏差（终点−起点） | 不可测 |
| NEAR/FAR 无干预冷启动验证 | 不可测（阻塞未解除，见第七节） |

（诊断清位下的观察值仅供参照、非无干预成绩：fx184 清位后 0x1d 驱动 6000→6012、fx185 6000→6008——这些是 0x1d 单步驱动而非景深包围序列，且未含回程腿。）

## 六、最终收尾要求状态

- 「关闭清位和临时诊断干预后冷启动，验证 NEAR/FAR 原生命令驱动虚拟镜头且固件收到反馈」：**因 P2 未源头修复而阻塞**，无法执行有意义的验证。所有干预均为 env 门控且默认关闭（RM3_SENTINEL/RM3_SENTSEL/RM3_FOCUSLOG/RM3_LENSCAP 不设即无效；QODER_2623_CLEAR 不设即无写入），无需还原文件即满足「关闭诊断」；lens.c 源码补丁保留（门控内），二进制含补丁。
- 按键桥关闭证据：qoder_focus.sh unset RM3_BLE_PIPE/RM3_CYCLIC/PREP；各轮 run.out 无 BLE/CHART 桥路输出；lens_ble_poll 无活动。

## 七、未解阻塞（按优先级）

1. **P2 — 0x2287 上游写入者与 record 8 字段映射**：已锁定 record 0x08 为唯一数据源（fx183/fx184/fx185 三重对照），但「全零应答→0x2285、垃圾→0x2286、随后更新事件→0x2287」的精确解析逻辑未定位。需 RE libObj 解析器（静态线索 0xa262f6/0xa2d2d4）后再在 lens.c 源头修复（使属性自然为非 2623 值），**勿盲填字段**。
2. **P4 — 0x1d 深度语义**：d2 含义未解；负 delta/回程未观测；`false &&` 禁用的 cyclic 周期反馈（0x41）未验证，固件位置闭环未证实。libmpr 0x2b1988 探针未命中（真实消费路径未定位）。
3. **景深包围**：依赖 P2 修复后才可跑六项记录。

## 八、下一会话复现指南

- WSL 项目 ~/a7r3proj；QEMU 构建 ~/emu/rm3lab/build；源码 ~/sony-a6400-qemu-11.1.3。watch29–32.so 已编译于 ~/emu/rm3lab/build/。
- 改 lens.c 后必须：`cd ~/sony-a6400-qemu-11.1.3/build && ninja libsystem_arm.a.p/hw_misc_cxd90045_lens.c.o && python3 ~/emu/r10_link.py`，检查退出码；禁止直接部署原板、禁止 pgrep -f 猜编译状态。
- 实验号从 **fx186** 起。每轮 ≤30 分钟，按真实进程/串口时间/日志增长判断；连续三次无进展必须诊断。
- 建议方向：① RE libObj 0xa262f6/0xa2d2d4 解析器确定 record 8 字段布局 → lens.c 源头修复 0xC06A；② 修复后无干预冷启动验证 NEAR/FAR 闭环 + cyclic 0x41 门控恢复评估；③ 六项景深包围记录；④ 若需观测回程腿，先解决 0x1d 负 delta 的输入来源（勿改景深包围算法本体）。
- 勿重走路线：全哨兵以外无差别的 MMIO 扫描、pgrep 猜状态、原板部署、无 RE 依据的 record 8 字段盲填。
