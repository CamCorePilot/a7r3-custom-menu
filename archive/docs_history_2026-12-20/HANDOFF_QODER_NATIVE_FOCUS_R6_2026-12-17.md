# 移交：A7R III V3.10 QEMU 原生对焦战役 R6（2026-12-17 白天）

> 承接 R3/R4/R5。本轮从“查 FAR/NEAR 键谁取走、链路断哪”起步，修正了自身工具错误，把链路推进到**DMF 模式下动作函数真实执行**，并首次完整澄清镜头应答链。
> 全程仅本地 QEMU；实体相机零接触；正式固件 fcc4d252 未动；诊断件独立目录（fxmenu3–10 / inputs-fxdiag3–10）。

## 1. 工具错误修正（推翻旧结论，务必知悉）
- **ARM RSP `g` 包必须小端解码**（每 4 字节倒序）。旧日志 `pc=3cf22104` 实为 **0x0421f23c**、`lr` 实为 **0x07daf669**、`r1` 实为监视的 msg 地址。→ “读 m[0] 的 RTOS 伪迹”判读**撤回**：那是 libc `memcpy` 内的源读取（0x421f000 基+0x23c），调用者是 DataflowInfra 接收器一族。
- **QEMU 插件 mem 回调不覆盖 MMIO 访问**：cal 窗口(0xF6000xxx)应答被固件逐字 MMIO 读取，但插件看不到 → 此前“收而不读/哨兵零命中”的结论**撤回**。
- **Z0 软断点并非哑桩**：必须传“清 bit0 的偶地址”；之前传奇数地址导致零命中。gdbstub 源码见 `target/arm/gdbstub.c:51-64`、`accel/tcg/tcg-accel-ops.c:129-155`。
- `Hg` 后恢复需 `Hc-1` 再 `c`；vcpu_init_cb 是三参；数据监视点重复触发需 删点→单步→加点。

## 2. 镜头应答链（已完整澄清，fx114–fx129）
- RTOS 从 cal 窗口读应答 → 由拷贝函数 **0x4ed320**（lr=0x285020 的调用者）搬入 RAM 缓冲 **0x62e76f00**；07 应答帧落 0x62e76f30（lens_id 0x8028 可见）；转移循环见 `[lenslog] p2m ... dst=f6000440/640/840`（即 cal RX 槽环）。
- 记录分发：0x740732 →(0x2c12d4 整流)→ **ARM veneer 0x7f1958 → id×8 跳表**（id≥7 表项为绝对 VA：id7=0x63615499、id8=0x6361dd45、id9=0x636353f1）。
- **帧长必须与期望精确一致**：把 03F 应答 +4 字节即导致固件停读并停发后续请求（fx123–126）。rx 表亲测：01(33,33) 07(2,35) **08(9,202)** 09(5,12) 0x3f(2,66)。
- 显示结构 0x640bacb0 由 0x62e76f00 缓冲派生（模板拷贝 0x4ed354/35c/450 + 07 分析器 0x2c8f18 写 +0x21..+0x23=7/1/0），**+0x4d/+0x4e（类别/执行器）只来自零模板，运行期无任何更新**（fx109–fx116，全握手+全流程+60s 空闲均验证）。
- 07 载荷 byte25 打标（RM3_L7B25）确认落点 0x62e76f4e，但**不影响** +0x4e → 二者非同一映射（fx128/129）。

## 3. UI 门与 DMF 支线（fx130–fx135 —— ⚠ 输入目录 bug 使 fx131/132/134/135 实际都跑在 inputs-r4mf2(MF=6)，结论撤回，待 fx137–fx140 修正矩阵）
> **勘误（同日晚）**：boot9.py 曾硬编码 FX_INPUTS=inputs-r4mf2，导致 fx131/132/134/135 实际均为 r4mf2 模块（MF=6、NEAR）→ 相关 DMF 结论**作废**。
> 修正后仅完成对照格 **fx137（MF6,NEAR）**：SWH 仍出现 2 次 Linux 调用（ms 64331/75915，lr=0x7a7ea09；间隔≈11.6s，与 NEAR 按下不构成一一对应，疑似随快门帧/UI 操作触发）→ "SWH=DMF+NEAR 专属路径"的解释**已撤回**；BLREC 43/49/4A 依旧 0，pos 6000。
> 矩阵 DMF4 / AF-S0 / DMF4+FAR 三格**按要求中止未跑**（用户叫停以省资源）。下一步最小格：FX_INPUTS=inputs-fxdiag9（DMF）单跑 fxNN 用 `boot9.py`（已修 FX_INPUTS 传递）+ `fx131cb` 插件，比对 SWH 时机与按下时刻的对齐关系。
- 模式单变量：MF(6) 门直接拦截（107/107 返回 0，R5/fx102）；**AF-S(0) 不解锁**（fx130：43/49/4A 仍 0）；AF-C 镜像已备（inputs-fxdiag8, bb671d63）未跑。
- **DMF(4)：每次 NEAR 按下真实进入 `viewUnified2::setFocusWaterHousing`（0x2e8dec）**（fx131，2 次 Linux 命中；R5 的“r0=0,r1=0”判读作废——实参为对象指针，lr 正常）。函数本体：构两个 0x14B 对象、设属性 **0x162/0x161**、经 0x155d9c 分发（PLT 桩，导入名解析尚不可靠）；另有 0x2e8e58 变体设 0x197=3。
- fx132 多环入口监视（SWH/L43/LIRO/SEQ9E 指纹 + 寄存器）：SWH 执行 3 次，但 **libObj 0x43e14c（0x650a 消息构造）、av-cam Liro(0xa7ea90)、SeqSync(0x9ef028) 全程零执行** → **断点收窄在：setFocusWaterHousing 内部 0x155d9c 分发 之后、0x650a 消息接收 之前**。
- fx133（DMF+NEAR 窗口全库 new-TB）：libObj 侧 2.5s 内无 0x43e1xx/0x650a 相关新代码；vn2/其它库不在 NTB(仅 libObj)/RTB(仅 av-cam) 覆盖内（插件盲区）。
- fx134（进行中）：**DMF+FAR 按下**（此前 FAR 从未以按下态注入过）单变量。

## 4. 实验镜像谱（全部保留）
| 名称 | 宏差异 | 模块 sha / inputs |
|---|---|---|
| fxmenu3/fxdiag3 | 原版诊断(5s触发, NEAR) | c20b3208 |
| fxmenu4/fxdiag4 | NEAR→S2 单变量 | 6300d649 |
| fxmenu5/fxdiag5 | +DKPTR(dkp 打印+1.5s 缓冲) | 5ceb4ace |
| fxmenu6/fxdiag6 | 重建 NEAR + dlsym 探测 | 0946c4f4 |
| fxmenu7/fxdiag7 | MF→AF-S(0) | fd794dbe |
| fxmenu8/fxdiag8 | MF→AF-C(2) | bb671d63 |
| fxmenu9/fxdiag9 | MF→DMF(4) | 693ac699 |
| fxmenu10/fxdiag10 | DMF+FAR 按下 | 28fda096 |

README：构建命令 = `build_ui_artifacts.py --zig ~/tools/zig-x86_64-linux-0.17.1/zig --fw-root ~/a7r3proj/dumps/emu/diagbuild/fwroot --define A7_DOF_BRACKET --define A7_LUT_MENU --define LB_RESIDENT --define LB_WATCH [--define A7_DOF_DKPTR]` + `make_v7_inputs.sh`（MENU= 覆盖）。源码已还原默认（MF=6、NEAR=0a）。

## 5. 本轮装置（可复用）
- `review_20261216/`：`qoder_rsp_run.py`（单读者 RSP 引擎：小端 g、Z0 偶地址、Hc-1、CALW 模式=立即连 cal 槽监视点）；`bus7.c/bus7s.c`（结构/缓冲写监视）、`bus9/10`（带 LR/源快照）、`bus11`（0x740732 字段枚举）、`bus12–16`（哨兵读写）、`bus17`（运行期缓冲自卸）、`bus18/19`（入口寄存器多探针）；`build/rs_hits.py`（--legacy-byte-order 可重析旧日志）、`build/fp_match.py`。
- 模型实验钩子（rm3lab 树，全部 env 门控默认关）：RM3_SENTINEL/SENTINEL2（记录载荷哨兵）、RM3_PAD（0x3f 加长）、RM3_L7B25（07 byte25）、RM3_RXLOG（RX 排空日志）。
- QEMU 源码位置：`~/sony-a6400-qemu-11.1.3/hw/misc/cxd90045_lens.c`（应答构造/拷贝/RX）、`hw/arm/sony_a6400.c`（cal 模型/calr）。

## 6. 下一步（按性价比）
1. 判读 fx134；若 FAR 按下在 DMF 出 0x43 → 继续补齐运动语义与回程。
2. 否则攻 0x155d9c 分发的**真实接收者**：给插件加“vn2 基址发现”（用 0x2e8dec 页面指纹运行时锁 base，再把 vn2 加入 NTB 偏移域），或对该 PLT 桩下 Z3 抓 GOT 读取→ 取最终目标函数；也可直接对 MWF InhInfo/模型层找 props 0x162/0x161 的消费者（libObj 0x43e14c 的调用者链上溯）。
3. AF-C 变体（fxdiag8）补跑一次即可关闭该分支。
4. 注意：真机 FAR 驱马达时的对焦模式未知，本项目用户可回忆提供（这是决定“门是否本就该开”的关键外部事实）。
