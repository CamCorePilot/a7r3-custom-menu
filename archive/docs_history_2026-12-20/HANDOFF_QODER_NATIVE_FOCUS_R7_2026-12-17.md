# 移交：QODER 原生对焦战役 R7（2026-12-17）——Codex 三问复核 + 本轮攻关结果

> 承接 R6 与 Codex 复核意见。本文件按用户要求：三问逐条判定（成立/部分成立/不成立+证据）、§二镜头限制链再分析、本轮核心目标进展、失败路线与投入建议。
> 红线：全程仅本地 QEMU；实体相机零接触；正式固件 fcc4d252 未动；诊断件独立目录。

---

## 一、Codex 三问判定

### 问题 1（SWH 函数识别可能有误报）：**成立**

证据：
1. `libObj.so+0x200dec` 与 `viewUnified2.so+0x2e8dec` 前 4 字节相同（2d e9 f0 41），32 字节不同：
   - libObj：`2de9f041 82b0 02af 0446 8846 03f798fb ...`
   - vn2：  `2de9f041 0546 00af 1420 0e46 6af62aee ...`
2. fx137 记录 `r3=0x05b2bded`：&~1 后减本 run 实测 lobby(0x592b000) = **0x200dec** 整——指向 libObj 函数，为误报嫌疑提供旁证（r3 非 PC，仅作旁证）。
3. 修正版探针（watch9/10/12/15：记录运行时 VA、32B 现场、按函数体 12B 判别、exec 时刻验证）终审：
   - **SWH_L（libObj+0x200dec）在 MF 与 DMF 各模式均执行 2 次，与 NEAR 按下无一一对应**（fx145/146/149/150/151 一致）→ 与焦点动作无关的 UI 函数；
   - **SWH_V（vn2+0x2e8dec, CmnViewModelWrpCameraWPHFocusDrive::setFocusWaterHousing）在所有轮次从未被翻译执行**（fx141–153）。
4. 结论：此前"DMF 下 NEAR 触发 setFocusWaterHousing"的结论**全部撤回**；R5 的 fx103"0x2e8dec 两次进入"同为此误报（其 viewtrace 匹配同页偏移+序言）。

### 问题 2（bus 系列 2 字节 Thumb 入口漏报）：**成立（且影响范围更大）**

证据：
1. QEMU `plugins/api.c:276`：`len = MIN(len, insn->len)` —— `qemu_plugin_insn_data(ins,b,4)` 对 16 位首指令只回 2 字节，`<4` 即被过滤。
2. 受影响目标（首指令为 16 位）：libObj `0x43e14c`(b0 b5)、libObj `0x43df2c`(90 b5)、vn2 `0x38d838`(b0 b5 82 b0)、createEvent `0x3c031e` 等——此前 watch5/6/7/8、bus18/19/20 与 R2 时代匹配器的"零执行"对这类函数全部是**假阴性**。
3. **额外重大发现（比 Codex 指出的更根本）**：R2 的四个"焦点候选"地址全部是 **libObj 偏移**，不是 av-cam：
   - libObj 0x9ef028 字节 `2de9f047 8eb0 02af...`（word 0x47f0e92d ✓）、0xa7ea90 字节 `f8b500af...`（word 0xaf00b5f8 ✓）、0x43e14c、0x43df2c 均在 libObj 完全吻合；
   - 同一指纹在真实 av-cam.bin（sha 35e3ff3f…）中搜索为 **0 命中**（0x9ef028/0xa7ea90 处为数据/空区）。
   - 故 R2/R3 中"av-cam 焦点函数零执行"的观测方向本身错误；这些函数（若在 Linux 侧执行）应改用 libObj 的观测。
4. 例外校正：R4/R5 用实测基址过滤的链路（84c154→287e84→28806c→3c31b0→3c30b8→3c00b0→3c031e→3c1ac4→3c08dc）**不受此缺陷影响，仍成立**；我 R6 中"createEvent/servant 等全零作废"的再否定**收回**（watch8 假阴性所致）。
5. 修正后新事实（watch15 精确 gating，exact-va 校验）：`ModelInhWrapper(0x595cfc)/ModelLensVersion(0x5a8110)/ModelCamera(0x458318)/L43(0x43e14c)` 等 libObj 真身**确实执行**。

### 问题 3（0x155d9c 分发目标已有静态解析）：**成立**

证据：
1. `readelf -r viewUnified2.so`：`008cbe08 R_ARM_JUMP_SLOT 002ce4d1 _ZN21CmnViewModelIfWrapper19requestModelExecuteEPKcmP9ParamList`（符号 size 0x1e，起点 0x2ce4d0）。
2. 桩结构确认：0x155d9c=`bx pc`(Thumb veneer)→ARM 桩 0x155da0（add ip,pc,#0x700000; add ip,ip,#0x76000; ldr pc,[ip,#0x60]）→ GOT 0x8cbe08 ✓（后两条 add 合并 +pc 常量，slot=桩+8+0x776000+0x60）。
3. 我此前的两个错误被确认：把 0x155d9c 当填充区（实为 veneer）、bus20 把 mem-cb 挂在首条 ADD 而非 ldr 上（该插件从未实际运行过，其零结果不存在）。
4. 动态佐证：RME 体（vn2 0x2ce4d0）在 fx141/142 被观察到翻译执行；MED（vn2 0x38d838，模型执行器薄壳→核心 0x38d0a4）在两模式常量运行（300+/轮）。`model/CAMERA` 字符串位于 vn2 偏移 0x62cace。

---

## 二、镜头限制链（uc_FocusActuatorType→0xA3D）再分析（回答 §二 五问）

1. **为何恒为 0**：+0x4e（及 +0x4d、+0x57 类别字节）所在结构 0x640bacb0 只在启动时由 0x62e76f00 缓冲派生（零模板 + 07 分析器写 +0x21..23=7/1/0）；该缓冲源自 cal RX 槽（0xF6000440/640/840）经 0x4ed320 拷贝；**全握手+全流程+60s 空闲无任何写入**（fx109–116）。07 载荷 byte25 打标（落点 0x62e76f4e 已证）不影响 +0x4e（fx128/129）。
2. **生成来源排查**：应答载荷确被内联解析（MMIO，插件盲区；calr 逐字节可见、07 的 lens_id 0x8028 清晰可见）；记录分发经 0x740732→0x7f1958 跳表；但没有任何路径把"类别/执行器"写进两处 RAM 视图；初始化模板=零；未发现 LENS-ID→能力表映射的写路径；校准数据路径无证据。
3. **缺失的初始化/协商**：08 应答（202B）被完整消费但内容全零（模型从未提供真实内容）——最可能的"类别字段真实来源"就缺失在这类载荷中；未见任何条件分支在运行时写类别字段。
4. **真机可驱而虚拟不可的解释**：真实镜头的 07/08 应答应携带非零类别/执行器语义（值域未知），使 Linux 侧 0xC06A=0x2286、A3D 解除；我们的虚拟镜头在结构上缺这一字段。
5. **0xA3D 是否决定性**：对 MF 路径是决定性的（fx102：107/107 返回 0，动作被拦截）；但 DMF 路径**绕过该门后依然无 BL 命令**（见下）→ **A3D 是必要门槛之一但非最终断点**。

---

## 三、本轮核心目标进展（§四：首个可归因的原生焦点消息）

**已取得（历史首次）**：DMF 模式下，NEAR 按下 ±2s 内 **L43（libObj 0x43e14c，0x650a 消息构造器）真实执行 2–3 次**（fx150/151/152；exact-va 验证 + 按下时间戳对齐：fx152 中按下 plugin_ms=95670，L43 于 97158/97684 执行）。
- L43 调用者 = **ModelCameraToInstance+0x11c0d**（r3=libObj+0x469f25；即相机模型推送处理器内部）→ 焦点参数确实随模型消息抵达消息构造层（DMF 专属；MF 0 次，fx149）。
- L43 体内确认：读参数 0x162/0x161 → 按 0x161 值 {0,1} 查表得方向/档位码（否则 0x135）→ 组装 **msg 0x650a**（`movw r2,#0x650a`，附 props 0x95dd/0x95de/0x3100）→ 经 0x438fe8 发送并登记待决响应 0x3e1d（0x3ec4f0）。

**断点（本轮最终）**：
- **SEND(0x438fe8) 在全部 DMF 轮零执行**（fx150/151/152）→ 焦点消息**尚未离开发送调用**；libmpr 的 0x650a 处理器（0x2b1988）与其后 RTOS 链路从未触发；真身 Liro(0xa7ea90，csmp r3,#0x650a 已实证) 从未翻译执行；BLREC 43/49/4A 恒 0；镜头位置恒 6000。
- L43 内部的具体退出分支尚未观测到（watch16 分支探针因"首执行读校验失败即永久丢弃"缺陷未点亮；watch17 修复后又暴露出 exact 门在 lobby 未定时放行假点的漏洞 → **fx153 判为无效轮，勿引用**）。下一步最小实验：修好 exact 门（lobby==0 时对有 exact 目标一律推迟验证）+ 分支探针（L43E162/L43OK162/L43E161/L43OK2/L43FAIL/L43SENDCALL）重跑一格 DMF，即可回答"0x162/0x161 是否齐全、send 是否被调、返回是否失败"。

---

## 四、可排除的路线 / 无效数据

- 已排除：SWH=焦点动作（误报）；vn2 setFocusWaterHousing 参与（从未执行）；"av-cam 焦点候选函数"（地址空间错，全部是 libObj）；R2 候选零执行的旧结论（匹配器假阴性+空间错）；AF-S 解锁门（fx130）；MF 直接放行（fx102）。
- 无效轮（勿引用）：fx131/132/134/135（输入目录 bug）；fx143/144（watch10 判别字节偏移错）；fx153（exact 门漏洞+按下戳失真）；watch16 分支探针数据；bus20（从未运行）。
- 仍有效的修正矩阵：fx137/fx145/fx147/fx149（MF6，inputs-fxmf13，模块 e33df826）；fx146/fx148/fx150/fx151/fx152（DMF4，inputs-fxdmf14，模块 f76ac7f8）；proc17 运行时回读证据：`dofam 6 6 1` / `dofam 4 4 1`。

---

## 五、投入建议与最终状态（§六）

- **最后一个已证实执行**（焦点链 DMF）：libObj L43 入口（0x43e14c），每轮 2–3 次、与按下对齐；
- **第一个确定未通过的条件**：L43 内部到 0x438fe8 发送调用之间（send 从未执行）；其后 libmpr 0x650a 处理器与 RTOS 环全部未触达；
- **缺失的硬件行为/协议语义**：①真实镜头的 07/08 应答中"类别/执行器"字段值域；②L43 参数 0x161 索引表（表值/0x135 兜底）的真实语义；③RTOS 侧 0x650a 对应物（av-cam 内无该常量，消费方疑似在 Linux 侧 libmpr→mprctrl→跨核通道）。
- **建议**：再投入一个受限会话（修 exact 门 + L43 分支探针 + SEND/Liro/mpr 处理器监视），若确认 L43 因参数/属性失败或 send 失败，则本课题**建议封存**——剩余部分依赖真实镜头应答语义（需要真机 UART 抓包才能补全），纯仿真已到信息边界。封存不影响已冻结功能（fcc4d252）。

## 六、装置与复现（全部在 review_20261216/ 与 ~/emu/）
- 插件：watch9（32B 窗口+首执行验证原型）、watch12（exec 时刻验证）、watch15（exact-va gating+全接线目标）、watch17（可重试版，exact 门待修）；
- 目标集（已验证指纹）：SWH_L 0x200dec / L43 0x43e14c / L46 0x43df2c / SEQ 0x9ef028 / LIRO 0xa7ea90 / MFOCUS 0x53114c / MCAM 0x458318 / MINH 0x595cfc / MLFW 0x5a7e84 / MLVER 0x5a8110 / SEND 0x438fe8 / A5E 0xa5e1c8 / AC04 0xac03ac / MPR650A mpr 0x2b1988 / RME_V vn2 0x2ce4d0 / MED_V vn2 0x38d838；
- 镜像：inputs-fxmf13（MF6, e33df826）/ inputs-fxdmf14（DMF4, f76ac7f8）；驱动 boot9.py（已修 FX_INPUTS 与按下 plugin_ms 戳）；
- 关键常量：lens 应答槽 0xF6000440/640/840；结构 0x640bacb0(+0x4d/+0x4e)；缓冲 0x62e76f00；cal 拷贝 0x4ed320（lr 0x285020）；分发 0x740732→0x7f1958；requestModelExecute GOT 0x8cbe08→0x2ce4d1。

**给 Codex 的复核请求**：请重点复核 ①fx152 的 L43 调用者判定（r3=libObj+0x469f25 与 lr=libObj+0x3ebed8，均落在 ModelCameraToInstance 区间——注意 0x3ebed8 落在 initializeConfig+0x4b4 系 nearest-symbol 需按区间而非名字复核）；②"L43 在 DMF 专属执行、SEND 从未执行"这两条事实；③§二 结论 2/3（类别字段无写路径）。

---

## 附录 A：L43 分支定稿轮（fx154–160，含仪器修正记录）

**仪器修正（诚实记录）**
1. watch18 修了"lobby 未定时 exact 门放行假点"；watch19 修了"被拒站点仍刷 EX 且额度耗尽"；watch20 修了 5 个分支探针的 b8 猜测字节（改用文件实测 16B）。
2. **watch21 修了最关键的注册撞车**：trans 原先对 po 相同的目标只注册第一个 → SEND(0x438fe8, po 0x4d0) 与 RME_V 撞车、MFOCUS(po 0x14c) 与 L43 撞车，**这些目标在此前所有轮次实际上从未被监视**。因此 fx150/151/152/155/157 中"SEND 零执行"**不是证据**，撤回。
3. 面包屑（P744/P6DC 等 PLT 探针）产生 ~7000 行/轮 的 fprintf，反而拖慢 guest、改变时序 → 已剥离为 watch22（轻量、多目标修复、无面包屑）。

**分支事实（fx157，watch20，唯一五探针均有效的 L43 轮）**
- 按下 plugin_ms=93673；L43 执行 3 次：+2261/+3018/+3957ms；
- 每次都命中 **L43OK162(0x43e198) → L43OK2(0x43e1b8)**；L43E162/L43E161（参数错误分支）从未命中 → **0x162/0x161 属性读取成功、参数齐全，不是参数缺失退出**；
- L43OK2 之后到发送点（0x43e260 bl 0x438fe8）之间为直线代码（表查+子调用，无 L43 内条件分支）；唯一事后分支 0x43e266 `cbz r0,0x43e292`——fx157 中 **0x43e292 未命中** → 要么 send 未被调用、要么 send 返回非零（**更正 R7 正文：0x43e292 是"send 返回 0"的分支，不是失败分支**）。
- **SEND 是否被调：仍未取得同轮有效观测**（fx157 时 SEND 因撞车 bug 未被监视；fx156/158/159/160 中 L43 又缺席）。结论标注为"待验推断"：L43 路径内无其他出口，send 大概率被调用且返回非零。

**L43 跨轮抖动（新现象，如实记录）**
- fx150/151/152/155 有 L43（DMF）；fx156/158/159/160 无（fx160 为轻量插件轮，排除"探针开销"解释）→ 疑似 UI/模型状态竞态：按键事件落在"可执行窗口"时才产生 ModelCamera 焦点参数推送。DMF 模式与按下本身每轮均确认（dofam 4 4 1 + dofk 0a 1）。

**复现下一步（最小）**
`FX_INPUTS=inputs-fxdmf14 QODER_PLUGIN=watch22.so python3 review_20261216/boot9.py fxNN` 重掷直至 L43 出现（watch22 已含 SEND 正确注册与五分支探针）；L43 出现的轮次里看 SEND/0x43e292 是否命中，即可闭环 send 问题。
