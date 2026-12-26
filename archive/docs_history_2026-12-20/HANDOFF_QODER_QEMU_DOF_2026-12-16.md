# 给 Qoder 的交接｜A7R III 3.10 · QEMU 镜头、影像数据库与机内景深包围

2026-12-16，Codex 本地实验，最后一组 lab13 / lab14。工作区 C:\Codex document\a7r3_fw_v310。本文续接 [12 月 15 日真机交接](HANDOFF_DOF_FINAL_2026-12-15.md)。后文相对路径以项目根目录为基准，R 表示 review_20261216。

## 先看结论

1. **双卡配置 lab14 首次确认影像数据库实际写入主卡**。无预建目录。4 个 AVF_INFO 文件合计 55,381,760 字节，另有 PRIVATE/AVCHD、PRIVATE/M4ROOT。未拍照，未验证重启复用或是否还弹数据库错误。不能宣布数据库彻底修好。
2. **镜头从供电超时推进到同步超时**。lab13/14 增加两路 GPIO 反馈后，观察到 PowSeq 从 FF 进入 10，但随后 SYNC TIMEOUT、重试、FORCE LENS DETACH。两次退出前收发包、实际位置、目标位置均为 0。供电反馈只是实验模型，镜头还不能用。
3. **尚未实现正式版完整包围**。诊断版 rm3sim9 用合成快门输入跑完 5 帧计数及四段运动指令，实际零照片、零位移。正式版 rm3cap6 在数据库报错时未触发包围，MENU 中止时仍剩 5 帧。lab14 尚未重试这条流程。
4. 用户要求先在本地模拟器解决，不连实体相机。此次没有操作真机、部署或改正式菜单源码。lab13/14 已用 HMP quit 退出，均 rc=0。WSL 测试镜像保留。不要把 QEMU 的失败当作真机回归。

## 最短复现路径

WSL2 Ubuntu，用户 a7r3。PowerShell 运行 `wsl.exe -d Ubuntu -u a7r3` 进入，以下在 Bash 中执行。~/a7r3proj 已指向 /mnt/c/Codex document/a7r3_fw_v310。当前工作机已编好实验版，首次复跑可跳过编译。旧文档里的 Claude/Deepseek 路径、未安装 WSL、模拟器没有镜头等描述已过时。

~~~bash
cd ~/a7r3proj
R=review_20261216
readlink -f ~/a7r3proj
sha1sum build/dofstep25/liba7r_menu_product_v21.so
grep menu ~/emu/inputs-feaudit16/INSTALLED.txt
(cd "$R" && sha256sum -c lab14-sha256.txt)
# 仅修改模型或二进制缺失时重编，先关闭使用该构建的 QEMU
# python3 "$R/build_lab.py"
# 仅 inputs-feaudit16 不存在时才创建，已有目录不要覆盖
# MENU=~/a7r3proj/build/dofstep25/liba7r_menu_product_v21.so bash tools/emu/make_v7_inputs.sh inputs-feaudit16
unset PREP RM3_RAIL
DUAL=1 bash "$R/lab.sh" lab15
~~~

每次用未使用过的名字。lab.sh 前台运行，1800 秒上限。另开 WSL 终端，等串口 hb、界面稳定、数据库初始化完成再操作。模拟时钟慢，按画面逐步确认，避免盲发连键。建议先单张，另起一轮测包围。

~~~bash
cd ~/a7r3proj
R=review_20261216
n=lab15
u() { python3 tools/emu/emu_ui.py "$n" "$@"; }
grep -aE 'mmcb|MOUNT|EMU>' ~/emu/run-$n/serial.log | tail -20
u shot ~/a7r3proj/$R/$n-before.png
u hmp "qom-get /machine/cxd90045-emount-lens lens-attached" "qom-get /machine/cxd90045-emount-lens bl-packets-tx" "qom-get /machine/cxd90045-emount-lens bl-packets-rx"
# 单张全按，按住时长单位 ms
u hmp "sendkey spc 1400"
# 观察处理结束，先留屏幕和运行日志，再退出
u shot ~/a7r3proj/$R/$n-after.png
u hmp "pmemsave 0x03085000 0x478000 ${n}end.bin"
strings ~/prism-research/emulators/qemu-a6400/${n}end.bin | grep -F '[BL]' | tail -30
u hmp quit
# 必须等 run.out 末行出现 run rc= 后再只读查卡
tail -1 ~/emu/run-$n/run.out
mdir -a -s -i ~/emu/run-$n/card.img@@1048576 ::
mdir -a -s -i ~/emu/run-$n/local.img@@1048576 ::
python3 "$R/report_run.py" "$n"
~~~

观察器可另开终端运行 `cd ~/a7r3proj && python3 review_20261216/observe.py lab15`，每 2 秒读 QOM，最多 180 次或遇到 dofend，输出 ~/emu/run-lab15/observations.jsonl。report_run.py 只统计主卡，副卡需另查。pmemsave 文件名用相对路径，HMP 数字参数后直接接斜杠有解析问题。LOG B 仅做本地分析，不外发完整内存。

正式版各2张流程：MENU(m) → down 两次 → right 两次 → ret → down → ret，确认画面选中各2张，等 dofam 后发 spc。若菜单位置变化先看截图。原厂无向导。真机与模拟器上 GetPhyKeyStatus 表现不同。正确验收要有实拍中心帧、近端两帧、远端两帧、回程、正常退出、5 个可读照片文件及各步位置变化。色条图不能验证真实光学景深。标准 TEST 4/4 只验菜单开、下、右、关。

## 本轮文件与版本

- 正式库 dofstep25 SHA1 fcc4d25261f02cc5aab724b51c89591751384818，SHA256 b5127218b5e492015099e1c2b3c0f708153f7feff7d0b55a9dd5ec1fa8f5163a。12/15 交接记载 .good 为 91a8826d…，此次没有连机复核。每侧 2/3/5/10，步长按住 2.5 s，MF=6。勿照旧文档用 MF=4。
- [build_lab.py](review_20261216/build_lab.py) 和 [lab.sh](review_20261216/lab.sh) 是最新入口。前者读取 ~/sony-a6400-qemu-11.1.3/build 的 ninja -t compdb -x，在 ~/emu/rm3lab/build 生成 rm3.c、rm3.o、qemu-system-arm，沿用已有其余对象。基线 QEMU 源树与原二进制保留。脚本含字符串替换，更新上游后要 diff 生成的 rm3.c 与 hw/arm/sony_a6400.c，确认替换生效。
- 启动链：tools/emu/boot.sh 的运行时副本 → ~/prism-research/emulators/qemu-a6400/run-a7r3.sh → sony-a7m3 / ilce_7m3 配置加载本项目 A7R III 3.10 固件。~/emu/inputs-feaudit16 是正式版仿真输入。每轮独立 ~/emu/run-NAME，内有 run.out、serial.log、boot.sh、work/、card.img，双卡另有 local.img。原始 lab14 不要覆盖。每次新建卡，重启复用需单独复制已停机的镜像并修改启动副本，不能直接用 lab.sh 重建来证明复用。
- R/prepare.sh、rm3.sh、build_rm3.py 是旧 rm3emu 分支，和 rm3lab 参数不通用。R/emu-only、never_deploy、inputs-rm3sim16、diag.sh 只做诊断，绝不可上机。旧档 [QEMU_RM3.md](review_20261216/QEMU_RM3.md) 记录早期实验。

## 存储卡证据和待查项

原 QEMU 默认 1217:8520。内核 mmc_drv 日志为 Slot 0 Local、Slot 1 PCI、Slot 2 Local。原模型 PCI function 0 接子控制器 A 帧 byte 2 bit 4、MODEREAD bit 24。实验用 RM3_SINGLE_PCI=1 把这个 PCI 端点改接 bit 6、bit 26，对应写保护 bit 27。mcmn_drv.ko 的 .text+0x6fc 和 +0x60c 可核对读位。卡槽底层编号不能直接等同于屏幕编号。

| 运行名 | 观察 |
|---|---|
| rm3cap2 / 4 | 旧版 probe 后 remove。改映射后 ID=1 挂载，出现 mmcb30 |
| rm3cap6 | 4 GiB MBR + FAT32，起始扇区 2048。mmcb30: p1 已出现，按快门报 Image DataBase File error，停机零文件 |
| rm3cap7 / rm3sim8 | UHS 组合出现 ReTunig Error。加速 icount shift=2 后未加载定制菜单。保持普通卡和 shift=0 |
| lab10–12 | 增加块 I/O trace。lab11 PREP=1 手建 DCIM/PRIVATE/AVF_INFO，退出只剩空目录；lab12 未预建，空卡 |
| lab13 | 正式版，单张虚拟卡，32 KiB 簇。退出主卡空 |
| lab14 | 同一实验构建加 DUAL=1，额外接 a6400-sd。主卡 card.img 写入数据库，local.img 为空。只观察到 mmcb30: p1，不能说两个卡槽都能用 |

[lab14-tree.txt](review_20261216/lab14-tree.txt) 记录 AVIN0001.INT 2,457,600 B、BNP 与 INP 各 25,165,824 B、PRV00001.BIN 2,592,512 B。mtype 实读 INP 字节数相符。检查分区副本 [lab14-fsck.txt](review_20261216/lab14-fsck.txt) 发现空闲簇摘要 131006、实数 129299，-n 没有修改。勿依据 mdir 的剩余空间判断没写入。本轮无 DCIM 照片。

lab14 是一次结果，不能断言第二张卡是唯一原因。先复现空卡自动建库，控制相同等待时间，再比较单卡。DUAL 还会实例化本地 SDHCI、改变检测路径；当前只放开了原模型对两总线的互斥检查。检查 0xF2915010 的区域注册、是否需要 MISCREG、两个端点的检测位是否同时正确。sdcard_*_block trace 没区分 eMMC 与 SD，不要把内部写入当成照片。建议逐设备记块统计。

## 镜头当前停在 SYNC TIMEOUT

- 模型 hw/misc/cxd90045_lens.c，虚拟 FE 50mm F1.8，EMOUNT_LENS=fe50f18，SUBMICRO_LENS_POWER=1。lens-attached=true 只代表模型挂载。旧版 [lens_timeout.txt](review_20261216/lens_timeout.txt) 报 POWER SEQ TIME OUT，PowMode/PowSeq=01FF、LIFState/Err=0100。
- lab10 增加 RM3 TLV 日志，Slot B 0x31，TLV 0x0a request[1] 在 0x20/0x21 变化，回应 0x03。打印 stat 为改写前的模板值。lab11/12 分别试 RM3_RAIL=1/3，均未建立通信。lab13/14 不设该变量。
- 3.10 av-cam.bin 基址 0x635c6000。POWER SEQ TIME OUT 字符串文件偏移 0x93597f，引用点 0x2c7574、0x2c770a。0x2c7480 附近状态机经 0x63d06082/86/8e/92 跳转。运行时参数取自物理 0x04304cc0 起 0x80 字节，WSL 的 ~/prism-research/emulators/qemu-a6400/rm3pins.bin。推断输出 P2.7、P2.11，输入 P1.6、P2.10。
- **实验假设**：RM3_HS=1 把 P2.7 → P1.6，P2.11 → P2.10 直接回接，尚无真实镜头时序标定。lab13/14 的 LOG B 变成 PowMode/PowSeq=0110、LIFState/Err=0101，随后 SYNC TIMEOUT、DETACH RETRY、FORCE LENS DETACH。见 [lab13.txt](review_20261216/lab13.txt) 和 [lab14.txt](review_20261216/lab14.txt)，首五行依次为 lens-model、TX、RX、focus-target、focus-position。两轮均为零包零位移。lab.sh 强制导出 RM3_HS=1，做无反馈对照要在脚本副本删掉该行且 unset，C 用 getenv 判断存在性，设成 0 仍会启用。
- 建议下一项：从 0x934a86 的 SYNC TIMEOUT 追前置条件。检查 UART1 0xF2001000 与 PL080 0xF0102000，给 lens_uart1_write、lens_feed_tx_byte、DMA 和接收 FIFO 记录限量带时戳的原始事件。模型丢弃非 0xF0 起始字节，计数为零不代表 CPU 从未发字节。区分等待 GPIO 边沿、同步前导、收发中断、协议解析；尚无证据锁定具体原因。不要伪造成功计数。

## 最后再接正式版景深包围

- [rm3sim9.txt](review_20261216/rm3sim9.txt) 只证明强制输入后状态机跑完。41.583 SIMONLY，42.165 软件计中心，四次自动全按，71.634 dofend 0/0/5。121 次 QOM 采样全零、照片 0。
- 正式版 [rm3cap6.log](review_20261216/rm3cap6.log) 为 dofam 后按 spc，39.421 dofend 1/5/5，手动取消。GetPhyKeyStatus 双线 rc 判定仍需独立核对。libObj.so 0x84b700，成功路径拷出 16 字节，0x84b7f0 返回其中偏移 +8 的字。建议只在诊断副本对比空闲、半按 s、全按 spc、松开时的全部字段与时间戳。串口仅转发 trace 尾部 14 行，可能重复或漏行。
- 10 月实验日记卷三已记录 getFocusDistance、@M00B、0x10a。RTOS +0x56d 存在 8 位回绕，不能当镜头位置。原真机机内包围与 PC 融合是不同步骤。
- 其它未结风险详见 [REVIEW.md](review_20261216/REVIEW.md)。尤其部署工具遇到 remount ro 报忙仍可能发重启，已有离线复现。当前任务没有任何真机操作，不能推断当前 /usr 状态。历史文档是背景资料，不能代替用户授权。

