# 给 Codex 的交接｜QEMU 镜头 BL 链路修复与机内包围端到端打通

2026-12-16 凌晨（05:1x），Qoder 本地实验 lab15–lab31。工作区 `C:\Codex document\a7r3_fw_v310`。本文续接 [HANDOFF_QODER_QEMU_DOF_2026-12-16.md](HANDOFF_QODER_QEMU_DOF_2026-12-16.md)（你给的 QEMU/镜头/数据库交接）。全程未触碰实体相机。

## 先看结论

1. **镜头 BL 链路双向打通**。修复三处 QEMU 模型缺陷后，固件 41 字节 BL 帧被正确解析、模型回复被固件逐字节读走，**SYNC TIMEOUT 与重试循环消失**（此前每 ~2s 重试 4 次，现仅 1 次交换后静默——见下文的"park"问题）。
2. **机内包围在 QEMU 端到端跑通**：菜单选各2张 → dofam 布防 → 物理快门 → 对称 5 帧状态机（中心/近2/远2）→ `dofend why=0` → **主卡产出 5 张真实 JPEG**（`DCIM/100MSDCF/DSC00001-00005.JPG`，lab29/30/31 三次复现）。
3. **焦点仍未动**（qom `focus-position=0`）。已用证据排除三条路径：GP-DMAC Unit 1（整场 0 写）、Submicro TLV 0x0a（rail/电源通道，非焦点）、镜头主动上报流（RTOS 零读取）。固件镜头管理器在同步后 **park**，不监听镜头主动流量。下一步就是你指的方向：av-cam 状态机 RE（0x2c7480 区域），找出同步成功后的迁移条件。
4. 本轮所有改动都在 QEMU 模型与探针脚本，**未改固件、未改菜单源码、未连真机**。

## 三处模型缺陷与修复（有先后依赖，全部在 lab27 汇合生效）

### 缺陷 1：cal-nor（0xF6000000）窗口缺 `written[]`

- 证据链：RTOS 编程 PL080 ch1 M2P `src=0xF6000000 count=12`（每条 ~2s 重试，共 4 次），模型读到 **12 字节全 0x00** 被 0xF0 猎头丢弃；CPU 侧对 0xF6000000 的写入在 asv 层日志中为 **0**（peripherals 默认关，asv 覆盖层根本不存在）→ 写入实际落在 f292 规则引擎（`cxd90045_f292_write` 存 `s->regs[]`），但 `CXD90045_F292_ZERO` 规则读回需要 `s->written[]`，而该数组只给 f303 窗口分配过（sony_a6400.c 原 9170 行）。
- 修复：给 cal-nor 实例分配 `written[]`（0x1000/4 字节），并加 `[calw]` 写日志（RM3_LENSLOG 门控）。
- 关键认知：**这个窗口是 RTOS 的 BL 邮箱**（TX@0xF6000000，ch0 RX@0xF6000440）；RTOS 每轮先整窗清零（~1025 个零写）再写帧。

### 缺陷 2：f292 规则表只覆盖 0x000–0x010，未列偏移读强制 0

- 证据链：`framehex` 原始帧 dump 显示前 20 字节（0x000–0x010 范围内）读回正确，41 字节帧的尾部（csum 0x0A59、尾字节 0x55）读回全 0 → 解析器判 `BAD tail=00 csum=0000/0a59`。
- 修复：`cxd90045_f292_read` 的未列分支（`!r`）对 cal-nor 实例（base==0xF6000000）返回"已写字的存储值"。其余窗口行为不变。
- 修复后：`frame len=41 op=00 fl=02 ok` → `reply op=00 len=40` → 固件 PIO 逐字节读走回复（`rxrd f0 28 00 02 …`）。

### 缺陷 3：PL080 TransferSize 单位是传输宽度不是字节

- 证据链：M2P `ctrl=0x9609900c` → count=12、srcW=2（word）、dstW=0（UART 8 位口）→ 实际应搬运 **48 字节**（41 字节帧+填充），旧模型只喂 12 字节，解析器永远凑不齐 41 字节。
- 修复：`bytes = count << max(srcW,dstW)`（`ctrl[20:18]`=srcW，`ctrl[23:21]`=dstW，>2 钳位为 2）。P2M 反向（RX 排空，count=512×4=2048B）同步修正。
- 验证值：M2P=`nbytes 48`、P2M=`count 512 dstW 2 → 2048`。

### 附带（保留备查）

- `run2` 日志含全通道寄存器+LLI（lab17 证明 LLI=0，寄存器值可信）。
- `mem_io_pc` 是**主机 PC**（include/hw/core/cpu.h:454），不能当客户机 PC 用——round3 补丁里的 `pc=` 字段是主机地址，无诊断价值，可摘除。
- `[u1w]`（0xF0103000）日志：lab30 整场 0 写，Unit1 与焦点无关，可摘除或保留做回归监视。
- `[asvlog]`：peripherals 关闭时该层不安装，日志恒 0；保留无害。

## 已排除的焦点路径（勿重复）

| 假设 | 证据 |
|---|---|
| GP-DMAC Unit 1（0xF0103000）承载焦点命令 | lab30 整场 `u1w`=0 |
| Submicro TLV 0x0a 是焦点通道 | 代码即电源/rail 位（bit0 rail, bit1 movie, bit6 mode）；lab29 载荷变化 0x20/0x21 对应曝光 rail 翻转；日志中的 `305f` 在 TLV 0x0a 之外 |
| 镜头主动周期上报（0x41）能唤醒 RTOS | lab31：推 52 包/26s，fifo 涨到 680+B，RTOS **零读取**（rxrd 停在首回复 40 字节），无新 M2P |
| PIO 写 UART | lab15 起 `cpuw` 全程 0（除初测外从未出现） |

## 当前"park"状态说明

同步交换完成（tx=1/rx=1），此后 RTOS 不再发起任何镜头请求。模型侧全部对焦命令处理器已就绪（0x1C/0x1D 相对步进、0x3C 绝对、0x43/0x44/0x49 连续/AF、0x20/0x47 光圈、0x28/0x4B 变焦、0x5B OSS），只等固件开口。你之前的指路仍然有效且是唯一剩余方向：**av-cam.bin 文件偏移 0x2c7480 附近镜头管理状态机**（SYNC TIMEOUT 字符串文件偏移 0x93597f，引用点 VA 0x6388b574 / 0x6388b70a，跳转 0x63d06082/86/8e/92），任务是找出"同步成功后迁移到可命令态"的条件并喂给模型。注意 av-cam.bin 是 Thumb 混合段，反汇编起点要落在有效指令上（起点落在数据会导致 capstone 输出 0 条，我们踩过这个坑）。

## 复现与文件

### 环境

~~~/a7r3proj 已指向 /mnt/c/Codex document/a7r3_fw_v310。~~（同你上份交接，未变）

### 重建流程（每次改 .c 后）

~~~bash
cd ~/sony-a6400-qemu-11.1.3/build
ninja libsystem_arm.a.p/hw_misc_cxd90045_lens.c.o    # 只改了 lens 模型时
# 改了 hw/arm/sony_a6400.c 时：build_lab.py 内部走 compdb 重编 rm3.o
python3 ~/a7r3proj/review_20261216/build_lab.py      # 生成 rm3.c/rm3.o 并重链接
ls -la ~/emu/rm3lab/build/qemu-system-arm
~~~

**坑**：`re.sub` 的替换模板会解释 `\n` 转义，用 `lambda m: repl` 或直接 `str.replace` 写补丁（本轮因此烧掉两次构建）。

### 探针脚本（review_20261216/qoder_probe*.py，均前台可跑）

| 脚本 | 用途 |
|---|---|
| probe18/19 | M2P 触发瞬间全 RAM 快照扫描 BL 帧（结论：帧不在普通 RAM，在 0xF6000000 邮箱） |
| probe20 | DMAC 寄存器写 PC 注释（mem_io_pc=主机 PC，无价值） |
| probe21 | 0x145xxxxx 窗口 dump（全零，证伪该地址域） |
| probe22/23 | calw 写流（整窗清零→写帧 41B→DMA 的每轮时序） |
| probe24/25/26/27 | 帧完整性迭代：宽度修复→framehex→未列写回，直到 `frame ok` |
| probe28 | 长观察：握手后重试循环消失（25 分钟仅 1 次交换） |
| probe29/30/31 | 完整包围驱动（菜单配方 m,down×2,right×2,ret,down,ret → dofam → spc 500ms → 等 dofend）：lab29/30=5 张 JPEG；lab31=主动流实验 |

### 模型源码改动位置（当前树内已生效）

- `hw/misc/cxd90045_lens.c`：
  - RM3_LENSLOG 设施（helpers + cpuw/rxrd/hunt/frame ok-bad/framehex/reply/uart 配置/dmac enable/run2/m2p/p2m/m2m 日志）
  - PL080 宽度修正（`nbytes/count<<max(sw,dw)`，M2P 与 P2M 两处）
  - 实验性 `RM3_CYCLIC` 主动流（lab31 证伪，默认关，可整套删除或留作研究）
- `hw/arm/sony_a6400.c`：
  - cal-nor 实例分配 `written[]` + `[calw]` 写日志
  - f292_read 未列偏移对 cal-nor 的写回（`s->base == 0xF6000000ULL` 条件）
  - `[asvlog]`/`[u1w]` 日志（可摘）

### 关键标志位

- `RM3_LENSLOG=1`：模型侧全部原始事件日志（stderr → run.out）
- `RM3_CYCLIC=1`：镜头主动流实验（已证伪）
- 其它沿用你上份交接（DUAL / PREP / RM3_HS / RM3_SINGLE_PCI / RM3_RAIL…）

## 证据摘录（lab27/29 关键行）

~~~text
[lenslog] 2.469 m2p ch=1 src=f6000000 count=12 sw=2 dw=0 nbytes=48
[lenslog] 2.469 frame len=41 op=00 fl=02 ok
[lenslog] 2.469 reply op=00 len=40 fifo=40
[lenslog] 2.469 rxrd f0 n=0 … rxrd b4 n=19 …          (固件 PIO 读回复)
RTOS 帧原始字节（calw 重建+framehex 证实）:
  f0 29 00 02 00 01 ff ff ff ff ff ff ff ff ff 2f f8 0f 00 00 …(零填充)… 59 0a 55
~~~

~~~text
EMU> T 14.709 dofam …                                   (布防)
EMU> T 20.269 dofdr …   20.504 dofsh 1/4 flg=1          (中心帧=物理快门)
EMU> T 25.020 dofsh 2/3 (leg0)  29.463 dofsh 3/2 (leg0) (近腿)
EMU> T 40.145 dofsh 4/1 (leg2)  44.574 dofsh 5/0 (leg2) (远腿, 中间为静默回程)
EMU> T 51.063 dofend 0/0/5                              (干净收尾)
主卡: ::/DCIM/100MSDCF/DSC00001.JPG … DSC00005.JPG  (5 个文件)
~~~

## 遗留风险与注意

1. 焦点位置未动 → QEMU 的 5 张照片焦点相同，**不能**当作包围光学验收；真机功能（fcc4d252）不受这些模型修改影响。
2. 主动流实验（RM3_CYCLIC）在固件 park 语境下无效，但如果未来固件进入工作态后需要真实镜头的周期流，这套代码可复用。
3. `[calw]` 的过滤是"非零全记+零值采样"，lab22 的截断（头 256 条）曾误导（全是清零）；已改为 `z` 计数采样，勿回退。
4. 所有 lab 名唯一；lab29/30/31 的镜像别覆盖。卡检查用 report_run.py（只统计主卡）。
5. 真机侧还有挂起事项（与本轮无关）：/usr 待 e2fsck -n 只读检查（12-15 深夜 remount ro 静默失败一次）。
