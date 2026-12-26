# Qoder 移交｜v8.2 虚拟卡写入与 B 门定时快门

2026-12-22 · ILCE-7RM3 FW 3.10 · 离线开发，未放行

## 交付目标

请在 C:\Antigravity document\a7r3_fw_v310 的 src/v82 上继续。WSL 用户 a7r3，~/a7r3proj 已确认指向这个目录。不要用旧 Codex 工作区。两条任务可独立推进，卡槽卡住时继续做定时快门。请直接修改、构建、测试，保留复现命令、日志和未通过项。仅用本地文件及 QEMU，不调用真机服务、USB、部署、刷机或重启脚本。用户希望最终整合后一次安装，本次移交仅解决下述两项。

- 机内仍为 v7.1 测试版。封存备份 backups/v71-test1-abba41ce1a44.zip，勿覆盖。真机已有 127 秒 B 门 14 位码值证据，见 build/v7-b14-test1/ARW_1202_1204.json。那次用户手按快门，不能证明定时功能。
- 先读 [上轮验收](build/v82-offline/STATUS.md)。主库 SHA256 为 5c0808ce8130798efc7d4ce7b36c193b3629eb770af5a7af0314fc1350021bf5。本次已复核。原有 LUT、景深包围、B 门 14 位、快门音、Wi-Fi 及独立触控链均须保留。不要将未验证的入口默认开启。
- 从项目根目录用 PowerShell 运行下方脚本。它会重新生成 build/v82-offline 中的构建和测试输出，改动前请另存基线。依赖同级 a7r3-dof-filename-lab/supervisor。脚本覆盖宿主和 ARM virt，整机 QEMU 需另跑。ARM 裸机用 cortex_a15+strict_align，之前未对齐访问导致 Data Abort 和 UART 空白。

~~~powershell
Set-Location -LiteralPath 'C:\Antigravity document\a7r3_fw_v310'
.\src\v82\scripts\verify_v82.ps1
~~~

## A．打通虚拟卡拍摄，再验证景深包围自动命名

### 已知证据

- [快门后截图](build/v82-offline/slot1.png) 显示 No memory card inserted. Slot 1。[串口](build/v82-offline/serial.log) 中 slot1 Bus type = 1、slot2 Bus type = 0，MMCD_IOCTL_MOUNT ID=0、hw_id=0。模拟器退出后 FAT 根目录只有 PRIVATE，没有 DCIM。块写计数、卡图标、探卡成功均不能证明生成照片。内核 ID 0 与界面 Slot 1 的映射仍未确定。
- WSL 保留 ~/emu/run-v82still/{run.out,serial.log,qemu_argv.txt,shots,card.img} 及 ~/emu/inputs-v82still。旧脚本 wait_ui 只看非黑像素，第一轮按键可能过早。上轮另在取景信息出现后手动补发了 h:300、spc:350。65 秒只是快速诊断窗口。没有明确错误时应按客户机时间、写入进度和界面判定，勿把固定超时直接当失败。
- 同级 ../a7r3-dof-filename-lab/acceptance/ 下读 PREFIX_SET_PROBE_2026-12-20.md、PREFIX_TIMING_REVIEW.md、EMU_STILL_PROBE_2026-12-20.md。另见 [旧移交末尾](HANDOFF_QODER_DOF_FILENAME_2026-12-20.md)。原厂菜单 Setup5 → Set File Name 已验证 DSC 改 DOF、关页后读回。预览 DOF01234 / _DOF1234，尚无实际写卡证据。旧实验强行走 PCIe 8750/8751、8520、8520 加 MISCREG 都没成功。曾经还出现过按快门后黑屏，需与本轮明确无卡提示分开处理。

### 最小复现

下列命令仅在 WSL Bash 执行。每轮换唯一名称，旧 emu_still_test.py 会删除同名运行目录。先检查可用空间，卡副本约 4 GiB。旧输入适合复现，改库后必须生成新输入。

~~~bash
set -eu
cd ~/a7r3proj
tag=v82q$(date +%s)
test ! -e "$HOME/emu/run-$tag"
test ! -e "$HOME/emu/inputs-$tag"
mkdir -p ~/emu/probe_module
cp build/v82-offline/liba7r_menu_product_v21.so "$HOME/emu/probe_module/$tag.so"
MENU="$HOME/emu/probe_module/$tag.so" bash tools/emu/make_v7_inputs.sh "inputs-$tag"
grep menu_product "$HOME/emu/inputs-$tag/INSTALLED.txt"
EMU_WAIT=65 EMU_POST=m:150:12 python3 ../a7r3-dof-filename-lab/acceptance/emu_still_test.py "$tag" "inputs-$tag" fx fe50f18
# 确认本轮 QEMU 已退出后再读卡
mdir -i "$HOME/emu/run-$tag/card.img@@1048576" ::/
mdir -i "$HOME/emu/run-$tag/card.img@@1048576" ::/DCIM
~~~

- 实际启动脚本 ~/prism-research/emulators/qemu-a6400/run-a7r3.sh，QEMU 源码 ~/sony-a6400-qemu-11.1.3。配方 ilce_7m3，fx 分支关闭 PCIe 读卡器，直接挂 a6400-sd，基础卡 ~/emu/run-fx241/card.img 只能复制使用。另用 inputs-a7m3 原厂输入做单变量对照。记录客机启动参数和已装菜单哈希。
- 优先核实原厂记录媒体优先槽、单卡模式、介质数据库就绪与卡检测引脚。先用 UI 切换记录槽做对照，再决定是否改 QEMU。追踪从介质识别到创建文件的第一处失败。先用普通快门实际写出并读回照片，再跑前缀切换。
- src/v82/menu-ui/product.c 的 ds_request、ds_tick、ds_finish 已接 cg_begin、cg_pending、cg_next、cg_end。中心帧由用户按实体快门触发，后续帧由队列触发。case 5 等待写入，300 个 tick 超时退出。检查超时后焦点与原名前缀恢复。dof_menu.c、dof_name.c、capture_gate.c 为当前代码。尚未注册真实 dm_source，模式默认关闭。禁止用模拟源冒充机身事件。
- 实现原厂前缀读取、设置、验证、序号与真实拍摄 ID 对应、每帧预期文件集合、写卡完成通知和异常恢复。保留原厂默认/自定义选择状态。当前 g->shot 只是本地计数。核对中心帧、跳帧、跨组晚到、RAW+JPEG、Adobe RGB、分组 D01 等、取消、用户中途改名、超时和恢复。只有拍摄前原名、包围组文件、结束后普通照片均能逐个查证，才算闭环。双卡没测就单列限制。

## B．把定时 B 门从模拟时钟接到真实固件事件

- 目标为 B 门按一次即可松手，45/60/90/120/180/240/300/600 秒及自定义秒数，自动结束，再按提前结束。独立于长曝 14 位。默认关闭，普通拍摄行为保持原样。
- src/v82/menu-ui/capture_gate.h 和 .c 有 cg_arm、cg_press、cg_poll、timed_ops。src/v82/tests/test_capture.c 为模拟回归，含计时回绕、取消、释放失败重试、100 轮与 DOF 互斥。当前没有产品菜单、实体事件、真实计时及快门反馈接线。不能把单测通过当成实际曝光。
- 查 product.c 的 ds_key、ds_tick case 7、DS_KEY_S1/S2 及 DOF_ALIVE。菜单关闭后目前只靠 ds_phase 维持 DOF 调度，定时需独立存活到确认释放。按键边沿去抖，区分物理按键与程序注入，避免重复触发。实际验证手指松开后曝光仍在进行，不能仅记录模拟按键发送成功。
- 同级 ../a7r3-ram-extension-menu/src/modules/a7r3_long_exp.c 和 ../a7r3-ram-extension-menu-notes/{LONGEXP_REVIEW,CONFLICT_REVIEW}.md 可供对照。社区依赖额外的 S2 处理和 UI 组件，不能直接假设本项目具备。先查现有固件可靠的开始、结束、曝光中反馈。优先复用已有接口。
- 计时依据单调时钟，明确从哪个曝光事件起算。处理按键丢失、模式改变、菜单退出、休眠、调度停止、快门释放失败。cg_poll 自身依赖被调度，必须有调度失效时的释放保障。释放未经证实前保持互斥，不允许下一次曝光。同步检查快门音触发次数及与 14 位开关的并发。
- 整机验证记录按下、松手、实际曝光开始、定时到期、释放确认、文件落盘时间。至少覆盖一次大于 30 秒的自动结束、一次提前取消、普通快门、与景深包围交替。对比 EXIF 与目标时长，单列模拟器不具备的反馈。

## 收尾

请在项目根目录新建 Qoder 回交 MD，写清改动文件、构建哈希、原始日志/截图、按运行轮次列出的成功和失败、剩余阻塞及最小真机测试需求。不要覆盖历史移交。两项均通过离线验收前不部署。后续安装还需单独修复部署脚本的旧 inode 保留与退出码检查，见 [安装记录](build/v7-b14-test1/INSTALL_LOG.md)。

