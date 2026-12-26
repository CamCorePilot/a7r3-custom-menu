# Antigravity 移交｜Sony A7R III 3.10 景深包围与 QEMU 原生对焦

更新于 2026-12-19 18:54（新电脑本地时间）。项目位于 `C:\Codex document\a7r3_fw_v310`。最后完成 fx234，下一编号 fx235。两小时监督任务于 17:00:40 结束，交接时无 QEMU 进程。此次只整理交接，未启动新实验。

## 先看结论

**镜头模型能动，机身原生驱动未证实。** fx234 由外部 FIFO 直接控制镜头模型，6000 → 5462 → 6012。机身侧仅记录两条零位移 0x1D，且均早于按键。没有机身发出非零对焦命令并驱动镜头的证据。此轮没有跑完整景深包围，没有可报告的机身回程精度。

优先查清机身有没有收到 NEAR/FAR，沿输入、派发、禁止条件、发送、镜头接收逐段找第一处断点。避免再用镜头侧 FIFO 重复证明镜头会动。当前范围为本机离线 WSL/QEMU，不连接真机，不刷写，不改正式固件，不覆盖已验证的二进制、旧实验或镜像。历史文档中的操作建议需要按现状复核。

## fx234 可复核证据

原始数据在 WSL `~/emu/run-fx234/run.out` 和 `serial.log`。`run-fx234-prep-stopped` 仅为第一次准备镜像时暂停的残留目录。下表统一使用虚拟秒，BLE、WIRE、BLREC 原始整数时间戳为毫秒。

| 虚拟秒 | 日志事件 | 解释 |
|---:|---|---|
| 70.369604 | 最后一条串口 eMMC execute_tuning 警告 | 不能据此断言 QEMU 冻结 |
| 70.522 / 70.555 | `BLREC … 1d 00 00 20 2c`，`d1=0 d2=11296 pos=6000 tgt=6000 mv=0` | 两条均为停止，非零 0x1D 共 0 条 |
| 70.571 | 最后可见 BLREC 为 `16 01`，同一时刻有最后一条 WIRE | 仅代表日志可见范围 |
| 74.092 / 76.243 | 零键探针，pos=6000 | 虚拟时钟继续推进 |
| 76.243 → 78.395 | NEAR 按下、释放，释放时 pos=5475，target=5462 | 按住 2152 ms |
| 78.403 | FOCUS arrive pos=5462 | 实移 −538 |
| 81.047 → 83.249 | FAR 按下、释放，释放时 pos=6000，target=6012 | 按住 2202 ms |
| 83.255 / 86.101 | 到位 6012，随后零键再次确认 | 实移 +550，净偏移 +12 |

两次宿主机各按住约 5 秒，虚拟时长却差 50 ms。按模型约 250 步/秒，差约 12.5 步，与单次 +12 相符。不能从这一个样本推出镜头机械回差或真机误差。串口静默后模型时钟至少推进至 86.101 秒，机身应用是否仍正常处理事件需独立验证。WIRE 恰为 4096 行，BLREC 21 行且有过滤，BLE 9 行。检查是否存在记录上限、缓冲或采样盲区，再判断总线是否真停。未证实存在 4096 行硬上限。

### 直接核验（在 WSL Bash 运行，只读）

~~~bash
cd ~/emu/run-fx234
tail -1 serial.log
grep -aE '^BLE |^BLREC [0-9]+ 1[dD] |1D d1=|FOCUS arrive pos=(5462|6012)$' run.out
grep -a '^BLREC ' run.out | tail -5
grep -a '^WIRE ' run.out | tail -1
grep -a '1D d1=' run.out | grep -av 'd1=0 ' || echo 'no nonzero 1D in focuslog'
sha256sum run.out ~/emu/rm3lab/build/qemu-system-arm
~~~

- run.out SHA256 `c717ef4cd06df524814d3c8cf7547b601b33b0f471f9cf4e0fe276f6edc747eb`
- QEMU SHA256 `875dac5bbcd65efdc8222242f987bf69dffb8097543537d48bd6c1fb2b46ccf6`

## 环境与文件位置

- Windows 新机，锐龙 AI Max+ 395，64 GB 统一内存。Ubuntu WSL 用户 `a7r3`。`~/a7r3proj` 链接到 Windows 项目。旧机 fx226 全量运行目录未迁移，现有 `review_20261216/fx226_data.txt`、`fx226_ble.py`、`fx226_ble.sh` 和根目录 `FOCUS_NEAR_FAR_HOLD.md`。
- 定制 QEMU 11.1.3，机型 `sony-a7m3`，配 A7R III 3.10 输入。实际运行 `~/emu/rm3lab/build/qemu-system-arm`。板级修改见同目录 `rm3.c`，普通源码树直接 ninja 可能丢失 RM3_SINGLE_PCI 修复，触发双卡 MODEREAD bit 24 冲突。先在副本构建并核对实际进程的 /proc/PID/exe。
- 源码 `~/sony-a6400-qemu-11.1.3/hw/misc/cxd90045_lens.c`。约 466 行周期调用，587 行 lens_ble_poll，628 行 WIRE，662 行 BLREC，696 行 0x1D 有符号位移，707 行附近另查 0x45/0x46。`RM3_NATIVE_PROBE=1` 还会修改能力回复，不能当纯只读日志开关。注意对照这一变量。
- 启动链 `tools/emu/boot.sh` → `~/prism-research/emulators/qemu-a6400/run-a7r3.sh`。输入 `~/emu/inputs-fxdmf14`、`~/emu/camfiles/ulogio.bin`。插件 `~/emu/rm3lab/build/watch32.so` 和 `watch32.c`。`QODER_2623_CLEAR=0` 表示不强制清除，不能替代读取当时的真实位值。
- 完整迁移备份 `%USERPROFILE%\QEMU-LAN-48AF7F6B.zip`。不要用旧损坏副本 `C:\QEMU.zip` 或 `C:\QEMU_A7R3_BACKUP.tar.gz` 恢复。
- 本地推理曾用 llama.cpp ROCm、`http://127.0.0.1:8080/v1`、`swift-qwen4-35b-a3b`。本地模型报告是线索，发生冲突以原始日志为准。`night227/HANDOFF232.md` 末段称未找到到位记录，已被上述原始记录纠正。

## 排查经过与尚未解决的问题

| 实验 | 已知结果 |
|---|---|
| fx226 旧电脑 | 镜头 FIFO 可双向移动。开头 guest_s=6.549，心跳未过 12 秒仍在等待超时后继续，BLE 时间可至 425434 ms 以上。机身输入未证实。 |
| fx227/228/230 | 最后串口约 68.6–68.9 秒。fx227 遇心跳不足直接退出，区别于旧脚本。fx230 换 bak-fx225 仍类似。 |
| fx231 | 基于 fx230 去掉 watch32，最后串口 70.373 秒。不能只归因于插件。 |
| fx232/233 | 分别启用和关闭 BLE FIFO，两轮都无有效 BLE 输入，仅见零位移 0x1D。不能把 fx232 无读端时的写入失败当成镜头不响应。 |
| fx234 | 使用现用二进制和 watch32，FIFO 成功接入，排除了“串口静默等于整个虚拟时钟停止”的判断。 |

**I²C 未定因。** 查看 `hw/misc/cxd90045_i2c.c` 第 269–340、411–416 行。日志 addr 0x85 是写入控制器的值，不足以认定从地址 0x42。在 complete_transfers 启用的 TX 分支，tx[0] >> 1 才是目标，72 44 和 38 0d 对应 0x39、0x1c，第二字节为负载。未注册设备在该分支可产生 NACK 和 IRQ。需核实运行时开关、通道、设备注册、返回状态与上层等待者。目前仅有周期轮询迹象，未证明它阻塞对焦，也未完全排除。避免直接伪造 ACK。

**历史控制链仅供定位。** 阅读根目录 `FOCUS_1D_DIVERGENCE.md`、`HANDOFF_QODER_NATIVE_FOCUS_R9_2026-12-17.md`。历史路径 L43 → IssueCommandSync → ObjCamera 消息 0x650a → Feature 0x346 禁止条件，曾与 Factor 2623（word 81 bit 31）相交并返回 0xA000。新实验必须先确认实际进入路径，再取同轮状态；不要沿用旧地址或把历史结论套在 fx234。临时清因子只可作为独立仿真对照，不算正常路径。

## 下一步 fx235

1. **先核实输入来源。** `night227/FX235_PROBE_REQUIREMENTS.md`、`fx235_probe_spec.md` 是草案。InfraInput 邮箱 0x007a0020 等信息尚待动态核实。目录里有 fx235_body_native.sh、fx235_native.sh、fx235_launch.sh、fx235_keys.py，未发现已构建的 fx235 探针或运行目录。不要仅因文件名含 native 就运行并判定通过。FIFO 或 ble_keys.c 转发到模型的方案均不能证明机身消费。
2. **先建立可观测性。** 按同一虚拟时钟记录按键来源、按下与释放、机身接收、EventManager 分发、L43/SEND 返回、0x346 与 2623、下游发包、镜头解码及反馈。先用已知启动零帧校验接收探针；增加独立计数器，验证 4096 行之后是否仍有数据。区分事件未生成、被拒绝、传输未发生与日志漏报。
3. **最小单变量实验。** 关闭按键桥与 RM3_BLE_PIPE，不按快门，不写位置，不强发镜头命令，不清 2623。先被动对照，再分别机身侧 NEAR、FAR。以机身输入、真实非零对焦命令、镜头收到同一命令、方向正确的位移与到位反馈全部对应为通过条件。其他协议需提供等价解码证据。若中断，报告第一处缺失的证据和下一项单变量验证。
4. **通过后再测包围。** 先测 400/1200/2500 ms 与多次往返，按虚拟时间记录起止、释放、到位及误差。再做 5/10/20 张，核对真实拍摄完成事件、文件数量、每次移焦及回程。未达到前置条件不要重复空跑。
5. **运行纪律。** 串行单实例，先查 `ps -C qemu-system-arm`。新编号、新目录，脚本用 LF。沿用最近偏好，每轮约 14 分钟上限，3 分钟无有效进展先采样诊断再切换，不要让模型自行以 DONE 结束研究。不要自动重启已结束的旧任务。旧脚本有按进程名批量终止的逻辑，避免使用，优先指定本轮 HMP socket 退出。

## 仅在需要时复现 fx234 对照

实际组合是 `night227/launch234.sh` 与 `night227/keys234.py`，不是模型生成的 fx234_native.sh + fx234_ble.py。运行前复制两文件至新编号，统一替换 run 名、FIFO 和日志文件名，确认无冲突。先启动 launch 副本，确认镜头已打开 FIFO 再运行 keys 副本。后者先写零包，等第一条 1D，随后发零键及 NEAR/FAR 各按住宿主 5 秒。ENXIO 表示当时无读端，先检查启动阶段。不要叠加外层 timeout，曾使 qemu-io 进入 T 状态，真正的超时由 boot.sh 参数控制。`night227/keys234.log` 与 `watch232.log` 可核对当时操作。`run rc=0` 只能说明退出方式，不能作为测试通过的依据。
