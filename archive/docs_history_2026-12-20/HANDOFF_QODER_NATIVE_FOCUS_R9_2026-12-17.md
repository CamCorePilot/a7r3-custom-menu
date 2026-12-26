# HANDOFF：QODER 原生对焦战役 R9（2026-12-17）——单因子因果实验与下游链路首通

> 全程仅本地 QEMU；实体相机零接触；正式固件 fcc4d252 与正式景深包围程序未动；按键桥全程关闭。
> 证据标签：【动态实证】【静态分析】【受控因果实验】【模拟器源头修复】【待验证推断】【已证伪】

---

## 1. 本轮核心结论

1. 【受控因果实验】FactorId 2623 (0xA3F) 是 0x650a 命令被拒的直接原因：A1（fx169）19/19 次 SEND 返回 0xA000 → B1（fx170）在 0x650a 处理器调用 0xc1f218(0x346) 前一刻仅清掉 `MWF::InhInfo::mp_inhTbl` word81 bit31 → 16/17 次 SEND 返回 **0**（1 次 0xffff）→ A2（fx171）取消干预后 19/19 恢复 0xA000。三重重复（fx172/173/174 基线也全 0xA000）。
2. 【动态实证】清位后下游被打通：L43 走成功分支 L43ZERO（0x43e292），**LIRO（libObj 0xa7ea90）执行 16 次**（基线 0 次），并出现**原生 BL 记录 record 0x1d**（16 次，`01 00 20 2c`×8 后 `00 00 00 00`×8）——基线完全没有。
3. 【静态分析】但当前虚拟镜头模型（lens.c）**没有 record 0x1d 的运动处理**（lens_rm3.patch 把旧的 opcode 分支整个换成 TLV 应答循环，仅回 id+0 字节），所以 B1 中焦点位置始终 6000。
4. 【受控因果实验 + 待验证推断】临时诊断（env 门控 R9_TLV1D）按旧协议语义把 record 0x1d 解析为 `(int16 delta, int16 spd)` = (+1, 0x2c20) 并调用 `lens_start_focus_move`：位置 6000→6001→6002→6003→6004，CAPTURE_REQ pos 同步；无崩溃。诊断已撤销，基线已还原（sha 校验一致）。
5. 【动态实证】P1：2623 在**启动期**（约插件 ms 74k，早于 lobby 就绪）由属性事件触发：`prop 0xC06A (uc_FocusActuatorType) 0x2285→0x2287` → 属性变更处理器（libObj 0xab2a34）→ 两次调用包装函数 libObj 0xab192c（r3=0 清旧值 a3d、r3=1 置新值 a3f）。**属性值 0x2287 的上游写入者尚未定位**（见 §5）。
6. 【模拟器源头修复】**未完成**。本轮没有任何正式修复；所有干预均默认关闭且已还原。

---

## 2. A/B/A 单因子实验对照表（同输入 inputs-fxdmf14，同插件 watch29.so，boot10.py）

| 组 | run | clear | L43 执行 | GATEHIT | GATE_CLEAR | I_RET 返回值分布 | L43ZERO | LIRO | BLREC 1d | 镜头位置 |
|---|---|---|---|---|---|---|---|---|---|---|
| A1 | fx169 | 0 | 19 | 19 | 0 | 0xA000 ×19 | 0 | 0 | 0 | 6000 不变 |
| B1 | fx170 | 1 | 17 | 17 | **1**（首个门） | **0 ×16**，0xffff ×1 | 16 | **16** | **16** | 6000 不变 |
| A2 | fx171 | 0 | 19 | 19 | 0 | 0xA000 ×19 | 0 | 0 | 0 | 6000 不变 |
| 基线补 | fx172/173/174 | 0 | 18/20/20 | 同 | 0 | 0xA000 全部 | 0 | 0 | 0 | 6000 |
| B+diag | fx175 | 1（+R9_TLV1D=1） | 14 | 14 | 1 | 0 ×14 | 14 | 14 | 8 (4 非零+4 零) | **6000→6004** |

单因子说明：B1 唯一的介入是在 `libObj 0xaeee5e`（0x650a 处理器里 `movw r0,#0x346; bl 0xc1f218` 的 BL 指令处）用 `qemu_plugin_write_memory_vaddr` 把 `mp_inhTbl[81]` 的 bit31 清 0，并回读确认：
- `GATE_CLEAR ok=1 wb=90028002 wa=10028002 r0=00000346`（fx170 第 225659 行）——只有 bit31 变化，其余位不变。
- 之后全部 17 次 GATEHIT 的 wb 都保持 `10028002`（**未被重新置位**，无并发重设）。
- fx170 第 8 次门命中（ms 133927）SEND 返回 0xffff（后续另一层结果，不是 0x346 门），随后该轮 payload 变 0；fx175 无 0xffff。
- A2 中 0 次 CLEAR、19 次全部 0xA000 → 干扰移除后行为恢复。

---

## 3. 2623 因果证据（能否认定直接阻塞）

【受控因果实验】成立为"充分条件上的直接阻塞点"：清掉单一 bit → 同一个函数调用点 `0xc1f218(0x346)` 的返回从"非零(0xA000)"变 0 → SEND 返回 0 → 下游 LIRO/BL 记录出现；恢复该 bit → 恢复 0xA000。且未改变其它位/其它因子（word81 只变 bit31）。
仍存两点保留：①第 8 次门的 0xffff 属于另一层（未展开）；②本实验是运行时清位，不等于"固件在正常状态会自行清它"（源头修复未完成）。

## 4. 2621 / 2622 / 2623 关联分析

- 【静态分析】`DefInh::sm_refTbl[0x346]`（libSysDef.so，行 0x300B）word81 掩码 = `0xA0000000`：**只含 bit29 (2621=0xA3D) 与 bit31 (2623=0xA3F)**，不含 bit30 (2622)。
- 【动态实证】`MWF::InhMgr::ChangeInhFactorStatus` 的调用显示 2621/2623 成对切换（同 InhMgr、同一时刻）：
  - fx172 ms72710 / fx173 ms74286 / fx174 ms74491：`a3d=0` 然后 `a3f=1`（lr=libObj+0xab194e）。
  - fx174 ms30328、ms54825：`a3d=1`（c06a=0x2285）。
  - fx172 ms52087：`a3d=1`。
- 【动态实证】信号源是属性 `0xC06A`（R5 已证为 uc_FocusActuatorType）的值：wrapper 调用参数 `r1=0xC06A, r2=0x2285→r3=0` 与 `r1=0xC06A, r2=0x2287→r3=1` 之后紧跟 INHCHG a3d 清 / a3f 置（fx174 ms74491）。映射推断：值 0x2285→0xA3D，0x2286→0xA3E，0x2287→0xA3F（【待验证推断】由地址差与掩码结构支持：只有 0x2286 不被 0x346 掩码禁止）。
- 【静态分析】libObj 0xa262f6 / 0xa2d2d4 的原始字节→属性值映射只写 0→0x2285 / 1→0x2286（else 走 error 日志分支）；**0x2287 的直接写入者未找到**（movw #0x2287 仅命中 libObj 比较/switch 与 libmpr 日志码，非属性写入）。【待验证推断】0x2287 可能是"未知/无效执行器类型(2)"的值，由另一条未定位的路径产生。

## 5. 2623 的置位来源（已确认部分）

- 置位函数【静态分析】`MWF::InhMgr::ChangeInhFactorStatus(DefInh::FactorId_t, bool)` libMWF 0x1ec8c → 更新 InhMgr 实例自身表，随后 `MWF::InhMgr::UpdateInhFactor` (0x1ed40) → `MWF::InhInfo::UpdateInh` (0x1de24) 合并到全局 `mp_inhTbl`。
- 调用链【动态实证】属性变更事件处理器 libObj 0xab2a34（遍历事件表）→ 调 libObj 0xab192c（包装；入口参数 r0=obj, r1=属性ID 0xC06A, r2=值, r3=bool）→ 内部 0xaaac14 求 factor id（对 `[obj+0xc]` 的成员调用 thunk 0xc1c2ae/0xc1c276/0xc1c292）→ 0xaaaace 取 InhMgr → `blx 0xff9f0`。
- 实例【动态实证】InhMgr=0x1c9aae50（fx173）/0x0031c4c8（fx174）/0x002a1690（fx172）——每次运行地址不同，同一进程对象。
- 上游状态【动态实证】WRAP(0xC06A, 0x2285,0)→(0xC06A,0x2287,1) 在 fx174 发生两次：0xdc3(哨兵)→0x2285 于 ms30328/54825（两个对象初值）；**0x2285→0x2287 于 ms74491（启动期、lobby 未就绪前）**。即 2623=1 是启动时由 uc_FocusActuatorType 值 0x2287 得出的，不是按键后产生。
- 【待验证推断】0x2287 的生成来源（很可能与镜头信息/能力记录 0x07/0x08/0x09 内容或某属性默认值相关；记录 0x08 的 202 字节应答目前仅 [0]=id、其余全零）。

## 6. 临时诊断干预及关闭方法

| 干预 | 载体 | 开关 | 默认 | 关闭/还原 |
|---|---|---|---|---|
| 单因子清位 | review_20261216/watch29.c（I_GATE 探针在 libObj 0xaeee5e）；编译于 ~/emu/rm3lab/build/watch29.so | 环境变量 `QODER_2623_CLEAR=1` | 关（=0 或不设） | 不设该变量即无写入；实验后无需改文件 |
| TLV 0x1d 诊断运动 | lens.c 临时补丁（环境门控 `R9_TLV1D=1`）；曾编入 ~/emu/rm3lab/build/qemu-system-arm | `R9_TLV1D=1` | 关 | 已还原：lens.c 从 `cxd90045_lens.c.r9base` 回拷并重编；`qemu-system-arm` sha256 与备份 `52ac1353…21f4` 完全一致 |
| 备份 | ~/emu/rm3lab/build/qemu-system-arm.r9base（sha 同文件 .r9base.sha256）、~/sony-a6400-qemu-11.1.3/hw/misc/cxd90045_lens.c.r9base | — | — | 保留备份备查；如不需要可删 |

## 7. 模拟器正式修复内容

**无**（本轮未做任何正式（默认开启）源码修改；基线 qemu-system-arm 与 lens.c 已还原校验）。下一步修复候选见 §18。

## 8. 禁止条件能否无干预自然解除

【待验证推断/未完成】不能。当前基线冷启动：uc_FocusActuatorType=0x2287 → factor 2623=1 → 每次 FOCUS_DRIVE_CMD 被拒。需要找到 0x2287 来源并修复模拟器/虚拟镜头使属性自然变为 0x2286（或使 2623 不置位）。

## 9. SEND 返回值变化（fx169/170/171）

0xA000×19 → [0×16 + 0xffff×1] → 0xA000×19。附带：I_RET 处其它寄存器在成败两种情况下相同（r1=80000004 r2=…e8 r3=0405012c lr=040445dd），说明它们不是返回值本身；返回值只看 r0。

## 10. 0x650A 实际到达的最深节点（B1，fx170）

L43 → SEND → MWF::ObjIf::IssueCommandSync → ObjCamera IssueCommandSync 覆写(libObj 0xa60ca4) → 0xaebb7c 分发 → 0x650a 处理器 0xaeee5a → [清位] 0xc1f218(0x346)=0 → 返回 0 → L43ZERO 成功分支 → **libObj LIRO 0xa7ea90 执行（rx16 次）** → **原生 BL 线出现新记录：帧 `01 <seq> 04 … 1d 01 00 20 2c`（记录 0x1d）**。watch23/29 的目标中 libmpr 0x2b1988（MPR650A）**未命中**（其真实消费路径尚未定位，【待验证推断】）。

## 11. 原生镜头总线及驱动命令证据（fx170）

- 日志：`WIRE 23952 01 d8 04 00 00 19 81 00 00 3a 00 00 00 08 00 00 1d 01 00 20 2c`、`BLREC 23952 1d 01 00 20 2c`（其余 7 次同 payload），后 8 次 `1d 00 00 00 00`。
- 帧第 3 字节是滚动序号（d5,d7,d8,…），不是命令 opcode；命令由载荷记录（TLV）表示（【静态分析】+【动态实证】）；`tx[0x1d]=5, rx[0x1d]=2`（lens.c 表）。
- 基线轮（fx169/171/172-174）**没有任何** BLREC 0x1d。

## 12. 虚拟镜头实际位置变化记录

- 基线/B1（无运动处理）：CAPTURE_REQ pos 恒 6000。
- fx175（B+临时诊断 R9_TLV1D，按 旧opcode 语义 int16 delta+int16 spd 解析）：`R9_TLV1D raw=0100202c d1=1 d2=11296 pos=6000` → 之后 `pos=6001/6002/6003/6004`；4 条 0 载荷记录（d1=0,d2=0）为停止。CAPTURE_REQ 依序 6000,6001,6003,6004。
- 【待验证推断】d1 是否就是相对步数、d2 是否速度/其它，仍缺协议语义证据（旧注释为猜测性转录）；固件是否读取到位置变化（闭环反馈）未验证。

## 13. 按键桥关闭证据

- 每轮经 `review_20261216/qoder_focus.sh`（其第 12 行 `unset RM3_BLE_PIPE RM3_CYCLIC PREP`）启动；
- 日志无 `BLE `/`CHART ` 桥路输出（桥文件 fd<0）；
- 输入仅通过 HMP `sendkey`（boot9/boot10）与 inputs-fxdmf14 既有固件模块；未启用 RM3_BLE_PIPE/RM3_CYCLIC。

## 14. 完整景深包围测试结果

未执行（P5 未到：原生镜头在无干预条件下仍不动，回程偏差不可测）。

## 15. 回程偏差及重复性分析

不可测（禁止写 0）。

## 16. 修改/新增文件清单及复现命令

新增（Windows 侧 review_20261216/ 与 WSL build）：
- `review_20261216/watch29.c`（=watch28→+I_GATE 探针+env 清位）、`watch30.c`（+InhMgr TB 探针）、`watch31.c`（+WRAP 入口探针）、`watch32.c`（WRAP 改指纹门）；
- `review_20261216/boot10.py`（boot9 + keep 期间每 4s 再发 HMP `sendkey spc`）；
- 编译：`cd ~/emu/rm3lab/build && gcc -O2 -fPIC -shared $(pkg-config --cflags glib-2.0) -I/home/a7r3/sony-a6400-qemu-11.1.3/include/plugins -o watchNN.so watchNN.c`；
- 运行：`cd ~/a7r3proj && FX_INPUTS=inputs-fxdmf14 QODER_2623_CLEAR=0|1 QODER_PLUGIN=/home/a7r3/emu/rm3lab/build/watchNN.so python3 review_20261216/boot10.py fxNN`；
- 备份：`~/emu/rm3lab/build/qemu-system-arm.r9base`、`~/sony-a6400-qemu-11.1.3/hw/misc/cxd90045_lens.c.r9base`；lens.c 诊断补丁已撤销，重建后 `sha256sum qemu-system-arm` = `52ac135314410534cd1097e1672a34d2247703e8741541b8b291641272ba21f4`（与 .r9base 一致）。

## 17. 全部关键实验编号及日志路径（WSL）

| run | 目的 | 关键日志 |
|---|---|---|
| fx169 | A1 基线 | ~/emu/run-fx169/run.out（GATEHIT 19, I_RET 0xA000 19） |
| fx170 | B1 单因子清位 | ~/emu/run-fx170/run.out（GATE_CLEAR 首行 225659；I_RET 0×16+0xffff；LIRO 16；BLREC 1d 16） |
| fx171 | A2 复归 | ~/emu/run-fx171/run.out（0×CLEAR, 0xA000×19） |
| fx172 | watch30 InhMgr 追踪 | ~/emu/run-fx172/run.out（INHCHG a3d→a3f 于 ms72710） |
| fx173 | watch31 WRAP（lobby 前漏打） | ~/emu/run-fx173/run.out（LOBASE 在 line 216654；a3f 于 216425 之前） |
| fx174 | watch32 WRAP 指纹门（成功） | ~/emu/run-fx174/run.out（ms74491: WRAP r1=c06a r2=2285/2287 → INHCHG a3f） |
| fx175 | B+TLV1D 诊断 | ~/emu/run-fx175/run.out（R9_TLV1D 8 条，pos 6000→6004） |
| 关联旧轮 | fx104(MF a3d)/fx168(INHTBL)/fx169.. | ~/emu/run-fxNNN/run.out |

工具：`review_20261216/verify_watch23.py`（v1 校验）、`trc_match.py`、`vfn_match.py`、`refs5.py`/`factors5.py`。

## 18. 剩余阻塞点、风险与下一步

1. **P2 未解**：0xC06A=0x2287 的写入者。建议：对属性变更事件对象（0xab2a34 处理的事件，含 0xc06a/0x2287）向上追构造点（在 0x9f57a2/0x9f579a 的取值函数加探针，或对写属性表的 `str` 做地址+/值监视），或检查 record 0x07/0x08/0x09 应答解析（当前 0x08 的 202B 应答全零）。若确认是虚拟镜头能力数据缺失 → 按协议填真实能力位（需先做对应 RE，勿盲填）。
2. **P4 协议语义**：record 0x1d 的 4 字节字段需确认（当前旧注释 (delta,spd) 只是猜测性转录；fx175 证明按此可产生位置移动但未证明协议正确）；此外固件读取位置的路径（周期状态记录如 0x41/0x44 等）目前模型多为 echo/零应答，闭环反馈未验证。
3. **libmpr 0x2b1988 未命中**：0x650a 的实际用户层消费点需再定位（LIRO 之后到 BL 帧之间的 Linux→RTOS 路径未逐跳证实）。
4. 风险：每轮 ~13-15 分钟且 L43 命中率有波动（本轮 7 轮全命中，早前有缺席轮）；多轮实验耗时长。

## 19. 是否值得继续投入（客观判断）

值得再投入一个受限周期：P0 因果已闭环，下游原生 BL 命令已真实到达虚拟镜头模型；剩余两个明确问题（0x2287 来源 / TLV 0x1d 语义与反馈）都是局部、可验证的 RE/模型问题，不需要重建 RTOS 或协议栈。若下一轮确认 0x2287 来自缺失的镜头能力字段并可在源头自然消除，则原生驱动闭环（P3/P4）可期；若发现必须大规模补全 RTOS 侧能力表才可，再评估是否封存。
