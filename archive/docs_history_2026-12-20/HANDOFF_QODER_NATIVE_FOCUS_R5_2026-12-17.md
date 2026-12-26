# 给 Qoder 的移交 · A7R III V3.10 原生镜头对焦 R5 · 2026-12-17

## 接手先看这里

**已找到 MF 对焦动作被拒绝的直接原因，尚未实现原生镜头运动。** 本轮最重要的突破是把 UI 的禁止条件追到机身收到的镜头执行器类型。建议优先确认 RTOS 里哪条镜头应答生成了这个字段。按键消费和 EventManager 入队、出队已有直接证据，无需重走 R3 的 GDB 路线。

- 全程仅限本地 WSL QEMU。用户要求先不连相机。未部署或修改正式固件，未启用按键桥。实验菜单含定时布防、MF 回读，快门中心帧用模拟按键触发。请保留正式版本、旧实验和原始日志。
- 本报告接续 [R4 实验记录](review_20261216/R4_NATIVE.md) 和 [R3 移交](HANDOFF_QODER_NATIVE_FOCUS_R3_2026-12-17.md)。R3 的多项函数零执行结论已被 R4/R5 推翻。build/fx-src 仍是换键实验源码，不能直接当正式版复编。
- Windows 根目录为 `C:\Codex document\a7r3_fw_v310`。WSL 用户 a7r3，根目录 `~/a7r3proj`。以下脚本和精简证据除特别说明均在 `review_20261216/`。原始记录在 `~/emu/run-fxNN/{run.out,serial.log,boot.sh,card.img}`。Linux ELF 在 `dumps/emu/diagbuild/fwroot/nflasha15/export/lib/`。下文库地址为 Thumb 指令偏移，av-cam.bin 地址为文件偏移，后者运行基址为 0x635c6000。不同轮次库基址可能变化。

## 一、从镜头状态到禁止对焦的证据

### 1. UI 分支已实测

viewUnified2.so 的 ViewBaseProduct::ProductMain 经虚调用进入 0x1ce8d0 路径。NEAR 在 0x1d18ea、FAR 在 0x1d18d2 调 0x1cd0a8，参数 0x9a，跳表落在 0x1cd6bc → 0x1ccfc8。若通过，NEAR 写动作 0x38c，FAR 写 0x38b。若失败则转 0x1da0ce。

0x1ccfc8 读取 proc 17 和 0x57。0x1cd004 加载 0x346，0x1cd008 调用 CmnViewModelWrpInhData::getInfoInhData(int)，PLT 0x159c60，GOT 0x8cd078，函数 0x3c1020。**当返回值非零且 proc17 != 4 时，0x1cd014 直接跳到 0x1cd07a 返回 0。** 不能单凭 proc17 != 4 判定失败。proc17=6 是本项目正常 MF。查询返回 0 时还有其他判据，不能假定放行。

[fx102 MF 实测](review_20261216/fx102/summary.txt) 的 107 次 0x1cd00c 观测均为 r0=1、[r7]=0、[r7+4]=6，107 次 0x1cd07c 返回 0。45 次 NEAR 返回点 0x1d18f2 均为 0。此轮未布 FAR 返回点，勿写为 FAR 直接计数。G5 日志顺序为 PC、r0 至 r7、lr、[r7]、[r7+4]，全部十六进制。详见 [完整门控记录](review_20261216/fx102/gates.txt)。

### 2. 查到唯一命中因素 0xA3D

libMWF.so 的 MWF::InhInfo::SubMakeInhFactorMsg 从 0x1e100 开始。0x1db68 取得 libSysDef.so 的 DefInh::sm_refTbl 行地址，数据文件偏移 0x164fc，虚拟地址 0x1e4fc，每行 0x300 字节即 192 个 32 位字。0x1e136 至 0x1e15e 对全局状态和功能掩码逐字按位与，首字排除 bit0。0x1e160 时 r10 是 Feature ID，r5 指向结果，r8 是字数。

[fx104](review_20261216/fx104/inh346.txt) 共 45 次读到 `INH 5411000 346 192 a3d`。0x346 静态掩码有 30 个候选，实测只有 0xA3D 生效。0xA3D 只在特征 0x16（近全表）和 0x346 中置位。见 refs5.py、inh5.c、factors5.py 和 [状态写入来源](review_20261216/fx104/factors.txt)。0x1ec8c 是 ChangeInhFactorStatus 入口，0x063dc94f 反查 libObj.so 为 0xab194e。

### 3. 0xA3D 与镜头执行器类型对应

[fx105 原始映射](review_20261216/fx105/source.txt) 中，libObj.so 的 0xab192c 收到 `SRC ab2ad1 263818 c06a 2285 1`，紧接着 `DEST a3d 263818`。SRC 为返回地址相对偏移、对象、属性、值、启停；DEST 为映射后的因素和对象。不同对象可各自设置或撤销因素，不能只取最后一行判断全局值。fx104 的实际按位与结果才是 MF 状态的依据。

libObj.so 0xa262f6 从镜头信息结构 [r5+0x76] 读字节。0 映射 0x2285，1 映射 0x2286，属性 ID 均为 0xc06a。0xa26350 异常分支引用 0xf97b54 的字符串 `CamMgr) ##### NID_LENS_INFORMATION uc_FocusActuatorType error[%d] #####`。另查 0xa2d2e4 一带的同类转换。该偏移属于机身内部信息结构，**不能直接当成镜头协议第 0x76 字节**。

由此可解释当前 MF 路径。机身报告的执行器类型为 0 对应 0x2285，映射到 0xa3d，功能 0x346 被限制，正常 MF 模式下 UI 直接返回 0。这个因果链由不同实验和静态反汇编交叉支持，尚缺只改虚拟镜头字段再验证全链翻转的对照。

## 二、最新追踪点，建议从这里继续

1. av-cam.bin 0x286f68 调 0x2cc28c，返回 0 走 0x286f72 写 0，非零走 0x286f7e 写 1。0x2cc28c 先调用 0x2cb338。fx107 中 0x2cb33c 从 0x646d57dc 读到 1，选择 0x2cc2a2 读取指针指向结构的 +0x4e，随后取低四位。**实读地址为 0x640bacfe，故结构起点为 0x640bacb0。** 读值为 0，0x286f72 写 0 到 0x64655c11。[fx107 日志](review_20261216/fx107/bus.txt)。另一分支才会走 0x2c17e8 / 0x2c1860。
2. 此处是很有价值的候选。尚未证明 0x64655c11 必然复制到 Linux 收到的 +0x76。fx106 的 STR76 普查有多个写点，不能用相同偏移代替来源证明。fx108 进一步在部分 RTOS 代码范围追踪 0x640bac00–0x640bb000，详见 [fx108 读写记录](review_20261216/fx108/bus.txt)。插件有每个哈希槽记录上限，不能由缺少 W 推断没有写入。
3. 下一轮先找覆盖 0x640bacfe 的写入，含从更低地址开始的半字、字、宽存储和批量复制，检查拷贝源、初始化顺序和指针切换。bus6.c 目前只覆盖部分代码，建议扩大到 av-cam 全文，并按访问宽度判重叠。同步核对镜头握手阶段 07、08、09 应答及解析表。不要先认定 08 的第 78 字节就是目标。可从 0x2c4fb2、0x2cbc3a 等读点反查结构使用。
4. 用真实协议语义填写**虚拟镜头应答**。观察 0x2cc2a2 低四位、0x286f7e、Linux C06A=2286、0xA3D 解除、0x346 的剩余因素、0x1cd07c 返回 1、动作 38b/38c 是否依次出现。避免强改机身状态、屏蔽限制、伪造成功或把按键直接送到马达。镜头侧原有 actuator_type 注释和字段仅是旧模型设定，未证明它与本机协议完全等价。
5. 继续追 0x1ccf28 / 0x1ccf46 → viewUnified2.so 0x2e8dec setFocusWaterHousing(signed char,int)，先记录两个参数，不能预设第一个就是物理速度。再看 libObj.so 0x43e14c、0x43e1b8、0x43e232（0x162、0x161 → 消息 0x650a）、0x9ef028、0x9ef826 和 0xa7ea90。拿到真正的机身 WIRE 和组合子记录后才能做马达解码、位置和停止反馈。0x43/49/4a 均仍是候选，不能因为名称猜测就驱动马达。

## 三、实验对账

| 轮次 | 用途和结果 |
|---|---|
| fx98、99、100 | 按事件对象和 ID 关联队列。fx98 止于出队，fx99、100 加入 dispatch。fx100 跟踪低位状态，单次最多 35000 个 TB，可能混入其他线程。均为部分轮次。 |
| fx101 | **正常 MF、无任何 QEMU 插件**。使用原 rm3lab 和 RM3_NATIVE_PROBE=1，仍是诊断镜头模型。按下序列 a5a5999595aa（a 近、9 远、5 快门，不含中心帧和半按）。dofend=5、总线 5 次请求，卡上只有 1 张。五次位置和最终 QOM 均 6000。RTOS 日志有 MkOpen 500 ms 超时。见 [test](review_20261216/fx101/test.txt)、[目录](review_20261216/fx101/directory.txt)、[总线对照](review_20261216/fx101/native.txt)。JPEG 数量断言未通过。 |
| fx102 | MF 部分诊断，证明 0x346 对正常 MF 的拦截。 |
| fx103 | 独立 DMF=4 部分对照。118 次许可判断仅 2 次返回 1，0x2e8dec 两次进入，均为 r0=0、r1=0，未验证参数含义，未证明驱动马达。见 [记录](review_20261216/fx103/gates.txt)。 |
| fx104 | MF 部分诊断，45 次特征查询仅命中 A3D。 |
| fx105 | 独立 DMF=4、只读插件、完整定时流程。209 次判断全部返回 0，未见 DRIVE，未复现 fx103 的偶发放行。5 次请求、5 张 JPEG 均解码，5168×3448，主图像素哈希相同。5 次位置均 6000、moving=0，无 43/49/4a 子记录。见 [门控统计](review_20261216/fx105/summary.txt) 和 [解码](review_20261216/fx105/decode.csv)。不能作为正常 MF 无插件验收。 |
| fx106、107、108 | 仅启动观察 RTOS，三轮 QEMU 均正常退出。fx108 采到 0x640bacfe 多处读零，未捕获覆盖它的确定写入。 |

[fx100 事件配对](review_20261216/fx100/routes.txt) 的 15070382/84/81 和 15070392/94/91 分别对应近、远按下、重复、释放。实际链路为 0x82e550 push → 0x82e564 分类 1 → 0x82cc9a 入队 → 0x82e516 移出及重新入队两次 → 0x82e54c 出队 → 0x82fa3c dispatch。例子是首次近移对象 0x1fec38，见 [明细](review_20261216/fx100/input_events.txt)。对象地址会复用，须按时间、ID 和生命周期一起判断。0x82e4c2 负责搬队列，不能直接当最终消费者。

## 四、复现和工具

在 WSL 使用以下命令。fx201 等仅为例子，运行前确认目录和对应插件文件名未占用。请串行跑验收，避免多实例改变时序。每轮诊断结束后再分析日志。

```bash
cd ~/a7r3proj/review_20261216
# 先读已有结果，不需要重跑
python3 pair5.py fx100
python3 gatesum5.py fx102
python3 refs5.py
python3 factors5.py fx104
python3 gatesum5.py fx105

# 选做新实验，均不连接相机
bash run_bus6.sh fx201
bash run_inh5.sh fx202
python3 factors5.py fx202
FX_INPUTS=inputs-r4mf2 bash run_sender5.sh fx203
python3 gatesum5.py fx203
# 无插件基线。使用原 rm3lab，不会自动切换到新编译的模型
bash native5.sh fx204
```

- `event5.c`、`dispatcher5.c`、`gate5.c`、`sender5.c`、`inh5.c` 为只读追踪插件。gate5.py、sender5.py、inh5.py 是生成器。gate5 和 sender5 当前布点比早期 fx102 更全。libObj 基址按 0x0592b000，viewUnified2 通过 0x84c15c 的回调指针减 0x287e85 得到。无命中先验证基址和寄存器读取。R4 的 watch8 有 Thumb 首条 2 字节漏报问题。
- `inputs-r4mf2` 已经恢复 NEAR=0x1c00000a；`inputs-r5dmf` 为 dmf5.sh 编译的模式 4 对照。已有输入集不要覆盖。DMF 在本轮只用来区分条件，不能作为成品修复。
- **独立镜头构建已准备，尚未进行字段变更实验。** build5.py 使用 ~/sony-a6400-qemu-11.1.3 的 lens.c 和 rm3lab 的 rm3.o，产物 ~/emu/rm3r5/build/qemu-system-arm。lens5.inc 提供默认关闭的 R5_RECORD 诊断开关，格式为十六进制记录 ID、十进制字节下标、十六进制 OR 掩码，逗号分隔。仅允许记录 07/08/09，索引 0 是记录 ID。这个开关只用于单变量验证，不能替代真实模型。可先用 `RUN5=lens5.sh bash run_bus6.sh fx205` 复核新构建零改动基线。RUN5 仅由 boot5.py 读取。其他脚本若要使用新模型，在独立副本中改启动脚本引用并核验实际二进制路径。
- 本地 LM Studio 的 Qwen 参与分析。首轮对象生命周期建议已采纳。第二轮误读 MF 条件，已按反汇编和动态寄存器纠正。local_r5*.txt 是建议原文，不作实测依据。

## 五、验收底线

当前没有原生运动，**回程偏差不可测**。禁止把 6000 不变当作零误差，也不要沿用按键桥时代的 −49/−45 步。排除桥、指令强改和位置重置后，至少三轮独立冷启动。每轮核对真实机身命令、虚拟马达启动和停止、位置回报、五个曝光位置、最终位置及回程差；独立核对五张卡上 JPEG 及解码。若要证明焦面变化，还需位置驱动的测试图，固定色条图不能证明光学效果。fx101 的写卡缺失与超时应单列排查，当前证据不足以断言二者存在因果关系。

