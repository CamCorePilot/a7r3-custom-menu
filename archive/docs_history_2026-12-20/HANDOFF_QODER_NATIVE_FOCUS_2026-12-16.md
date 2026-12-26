# Qoder 接手 · 原生机身到镜头驱动 · 2026-12-16

仅在 WSL 本地测试，不连接相机。先看 [fx54 原生对照分析](review_20261216/fx54/native.txt)、[按键与快门日志](review_20261216/fx54/result.txt)、[JPEG 解码结果](review_20261216/fx54/decode.csv) 和 [前序工作](review_20261216/FOCUS_PROGRESS.md)。

## 本轮结果

**原生驱动尚未打通，回程偏差不可测。** fx54 共 3051 帧、一次握手、5 次拍摄请求，5 张 JPEG 都完整解码，5168×3448，主图像素一致。五次拍摄和最终均为 6000，moving=0。仍见 MkOpenEndCallback 500 ms 超时。按键桥测试 fx51、fx53 的 −49、−45 模拟步不能套用到原生路径。

根据四次自动 S2 到 19 03 的时间差估算时钟偏移 99 ms，每段按键剔除两端各 300 ms，保留近、远各四次。比较 payload 时保留附加记录，去掉帧头序号。FAR 的 494/494 帧在 NEAR 也出现，NEAR 的 477/510 帧在 FAR 也出现。没有稳定的方向判据。仍需检查按键边沿、状态反馈和上层分支。没有发现独立的 1C/1D/1F/3C/43/44/49/4A 记录。

## 实际缺口

fx53 的五个焦平面来自 OSAL 按键桥。原生路径还有两处未完成。第一，机身侧尚未确认发出能区分 NEAR / FAR 的 BL 记录。第二，当前独立构建中 lens_start_focus_move 唯一调用在 lens_ble_poll。旧 WSL 树的 switch(opcode) 把偏移 4 的周期序号当作了命令，不能直接恢复，否则随序号轮换会假动。要先证明真实帧中哪个字段表示运动，然后按偏移 5 开始逐条解码，接马达定时器并返回位置/忙闲状态。

## fx54 的新增证据

- 本轮使用现有镜头 FE50F18 和原 dofstep25 菜单。run_focus.sh native 清除了 BLE_HLE 和 RM3_CHART，生成的 boot.sh 没有 -plugin 且没有 keys.fifo。开启的是 [native_probe.inc](review_20261216/native_probe.inc) 的实验能力声明和日志。它只在 RM3_NATIVE_PROBE 存在时生效，恢复对照要 unset。未改动原机文件或 Qoder 的 QEMU 源树。
- 01 的能力位按 (ID−1) 编排，在已有能力表上增加 r[9]=0x0D、r[10]=0x03，即 41/43/44/49/4A。av-cam.bin 0x2c49b8 起检查 41–4A 任一支持位。QEMU HMP 读 0x04659234 首字节确为 01，0x040bacb0 的能力块含 0x00030d40。这仅证明固件识别到能力位。BLREC 记录解析出的非 03/04/2F 子命令，包括拼在周期帧后的子命令。WIRE 保留完整 payload，可复核方向差异。
- 目前 08 回答只有 ID，后面是 201 个零，09 也是空数据。05/06 虽然长度与序号正确，却没有填入有效焦点位置、限位、驱动状态。此时即使机身显示 MF，也不能推断它允许远程调焦。不要只扩大能力掩码或写死方向。
- 另一个待查点是 07 的字段。现有模型 r+3 放了 0x8028，r+10 放了 1。固件 0x2c78a0 读镜头信息区 +0x2b/+0x2c，即 07 的 r+10/+11。0x2c1d9c 将这里的值与 0x8036、0x8037、0x8038 比较，提示此处可能才是型号相关字段。+0x24 另有 0x0c06 的比较。当前没有证据确定所有字段映射，不能宣称镜头信息完整。

## 建议先定位固件有没有请求调焦

本地 dumps/emu/diagbuild/fwroot/nflasha15/export/lib/libObj.so，SHA1 70f74c709a9ee6c9da940fc021787108f7cfa65e。以下是静态候选探针，Thumb 文件偏移，不是已命中的动态路径。运行时先核对模块和加载基址，保留原始日志。

1. 0x43e150 附近加载 ActionExeFocusDrive，0x43e17a 取 0x162。确认按 NEAR/FAR 时该分支是否执行。
2. 0x9ef826 传 0x4027，0x9ef83c 调 0xad21f4，紧接着检查是否返回 0，失败路径记录 SeqSyncFocusDrive。记录参数及返回值。
3. 0xa7ea94 附近 SetFocusDriveForLiro 相关逻辑分别比较 0x650a 与 0x75e6，匹配时去 0xa7eb24。关注消息是否被转换。若没命中，要从 OSAL 0x007a0020 消费端继续查，不要假定这个动作就是 BLE 路径。
4. 只有确定机身发到 BL 后再实现驱动。验证时禁止从按键、时间表、日志或照片编号推算位置。每次拍摄前记录真实位置和运动标志，5 张必须有双向位移，最后测回程。原生镜头未移动时，回程偏差应报告无法测量。

## 复现

在 WSL Ubuntu 用户 a7r3 下运行。fx54 目录保留，不要复用。下方 fx55 为新编号示例。

```bash
cd ~/a7r3proj
python3 review_20261216/lens_lab.py
RM3_NATIVE_PROBE=1 bash review_20261216/run_focus.sh fx55 native
python3 review_20261216/native_audit.py fx55
```

原始记录在 ~/emu/run-fx54/。当前扩展的能力声明是诊断选项，不表示这些命令已经实现。若记录出现新命令，应保留原始 WIRE 字节并按当前动态长度表校验，不能仅凭猜测的 opcode 解释速度、方向或位置。
