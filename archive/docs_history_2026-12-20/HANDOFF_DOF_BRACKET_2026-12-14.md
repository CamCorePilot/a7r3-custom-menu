# 移交说明：V7 菜单「景深合成」机内一键对焦包围连拍

日期：2026-12-14　状态：**调研完成，代码尚未写，相机未触碰**

## 1. 目标
把 V7 菜单里「景深合成」（`menu-ui/v7_menu_data.c` 中 `v7_items[21]`，选项 关/5张/10张/15张/20张）做成：选档位后菜单自动关闭，相机在本进程内自动步进对焦并连拍 N 张，照片存 SD 卡。**不做机内融合**，融合仍在 PC 用 `tools/dof/stack.py`。

## 2. 铁律（来自 PROJECT_ARCHIVE_2026-12-14.md §9）
- 绝不主动触碰实体相机，用户明确说「可以装/插好了」才部署。
- 先离线写代码 + 单测 + QEMU 验证，汇报后再上真机。
- 部署用 `tools/deploy_so.py`（`.new` + `mv`、保持硬链接、属主 `57285:1000`、`0755`，之后 `remount ro` + `sync`）。部署前把 `/usr/lib/liba7r_menu_product_v21.so.good` 同步为稳定版 sha1 `91a8826d273274cae7026530df0ee67ce2b0b45b`。
- 不新增常驻 `fork`（会导致 USB 服务模式黑屏）；不在 fork 子进程里调 `im.elf` 内部对象。
- 不动 `graphics.c` / `lean_view.c` 的 create/observe/destroy 生命周期。
- 不要 `ls` 项目根目录（文件太多），按子目录查看。
- Zig 编译设 `$env:PYTHONUTF8='1'`；避免链式三元返回 const 指针；链接后 `DT_RELCOUNT=0`。
- PowerShell 5.1：内联 Python 引号易坏，用 here-string 管道给 python（`@' ... '@ | python -`）。

## 3. 代码基线
- 工程：`C:\Codex document\a7r3_fw_v310\src\a7r3-native-ui`（不是 `c:\Antigravity document`，那里只有早期解包固件）。
- 构建脚本：`scripts\build_ui_artifacts.py`，用 `--fw-root`、`--define` 传宏。
- 线上 `liba7r_menu_product_v21.so` sha1 `91a8826d…`，sha256 `08998b7c…a67f`，产物目录 `build\lutmenu-cam`。含 `A7_LUT_MENU`、`LB_RESIDENT`、`LB_WATCH`；**不含** `A7_DOF_PROBE` / `A7_NET_LOG` / `A7_MWF_PROBE`。
- **WSL 坑**：`~/a7r3proj` 当前指向 `C:\Claude document\a7r3_fw_v310`，QEMU 测试前必须改指 `C:\Codex document\a7r3_fw_v310`。QEMU 脚本 `tools\emu\try_build.sh NAME BUILD_DIR TEST`。

## 4. 现有可用结构（`menu-ui/product.c`）
- `timer_callback`（约 1162 行）：UI 主进程内 100 ms 常驻定时器。`DOF_ALIVE()` 为真时菜单关闭后仍保持 100 ms 节拍（现有宏只在 `A7_DOF_PROBE` 下启用，需改成新宏的 `dof_phase!=0`）。
- `pm_get(proc,&v)` / `pm_set(proc,v)`：读写相机设置。proc：对焦模式 17（MF=4）、MF辅助放大 240、驱动模式 9。
- `v7_write_opt`（约 372 行）：选项提交点，景深项（proc=-1，kind=2）在这里加触发钩子，参照 LUT 项 `idx==lut_item()` 的写法。
- `close_page(0)` 关菜单；`s1_exit()` 用 `push_key(0x15010022/21)` 发半按退出菜单模式（菜单关闭后可能需要它，否则相机会重新打开菜单）。
- `push_key(id)`：通过 `s.a.navigation` 推 UI 事件，id 是 `0x15xxxxxx` 的 UI 层事件，**不是**下面的底层输入键。
- 提示文案：`v7_menu_data.c:1313`，当前 `"未接通：序列请手动拍"`，改成 ≤63 字节的新说明。

## 5. 前人探针为什么失败（勿重复）
- `dofprobe v1-v5`：`pm_set(297)` + 间隔拍摄 529，530/531/532 不可写、无逐帧完成信号，30 张只步进 1 次。
- `mwfprobe`：用 PC Remote 专属 `0x610c/0x15`，且在 `fork` 子进程里调 `ObjIf::IssueCommandSync`（子进程缺工作线程、无 PC Remote 会话），恒返回 rc=4。

## 6. 逆向发现：本进程输入注入（libObj.so，只读反汇编）
路径 A，OSAL 邮箱：`libBTUtils.so` 的 `SendEvtToInput`（@0x3220）`osal_valloc_msg_wait(0x007a0020,&msg,0x10,1)`，`memset 0`，`msg[-1]=sender_tag`，`msg[0]=key_id`，`msg[2]=state(1按/0放)`，`msg[3]=param`，`osal_snd_msg(0x007a0020,msg)`。
路径 B，`libObj.so` 导出 `snd_InfraInputEvent_to_InputServant(void*evt24)`（@0x3c00b0，Thumb，拷 24 字节后 `osal_snd_msg`）。`InputService::callback_direct` @0x3c30a8，`callback_lens_dial_signed_speed` @0x3c1f98（电子对焦环，正数发 key+0xa，负数发 key+0xb）。

**已纠正的键码**（按 ELF vaddr = 文件偏移 + 0x8000 解析表项 `{key, strptr}`；旧摘要里的值差 1，以此为准）：

| 名称 | 值 |
|---|---|
| KEY_UM_CONNECTOR_PHOTO | `0x0a00000c` |
| KEY_UM_CONNECTOR_FOCUS（半按） | `0x0a00001d` |
| KEY_UM_CONNECTOR_FOCUS_FAR | `0x0a000026` |
| KEY_UM_CONNECTOR_FOCUS_NEAR | `0x0a000027` |
| KEY_LENS_FOCUS_RING | `0x12000003` |
| KEY_TACT_FOCUS | `0x1f4` |
| KEY_TACT_CAP | `0xa7` |
| KEY_TACT_MENU | `0x1ab` |
| KEY_TACT_ENTER | `0x1ac` |
| KEY_BLUETOOTH_LOWENERGY_HALF_SHUTTER | `0x1c000004` |
| KEY_BLUETOOTH_LOWENERGY_SHUTTER | `0x1c000005` |
| KEY_BLUETOOTH_LOWENERGY_FAR | `0x1c000009` |
| KEY_BLUETOOTH_LOWENERGY_NEAR | `0x1c00000a` |
| KEY_REMOTE_FOCUS_DRIVE_NEAR_FAR | `0x1a000025` |

**未验证**（实现前必须先搞清）：
1. 邮箱 16 字节消息 vs InputServant 24 字节事件的字段布局，两条路径应选哪条。`libObj` 内 `0x81ec20` 附近另有一条发往 `0x007a0020` 的 helper，还没读完。
2. 相机没接遥控器 / 线控时，是否响应 `UM_CONNECTOR` 或 BLE 键；对焦步进幅度未知。
3. 注入的 S1/S2 是否会触发单张拍摄并有可靠的「写卡完成」信号（现无，只能用固定节拍 1.2–2.0 s）。
4. MF 辅助放大开着时，对焦步进会触发放大，需临时关 proc 240 并结束后恢复。

## 7. 待办（按顺序）
1. 把 WSL `~/a7r3proj` 指到 Codex 目录。
2. 读完 `libObj` 的 `0x81ec20` 邮箱发送 helper 与 `InfraInput` 接收解析，定下注入格式（可参考 `libBTUtils` `SendEvtToInput`）。
3. 在 `product.c` 加编译宏（如 `A7_DOF_BRACKET`）包住的状态机，仅在 `timer_callback` 内非阻塞推进，**零 fork**：
   - 在 `v7_write_opt` 检测景深项选到非「关」档位：复位显示值为 0，设 `dof_rem=N`，`close_page(0)`（必要时 `s1_exit()`）。
   - 保存并设 MF（proc 17=4）、关 MF 辅助放大（proc 240）。
   - 每帧：（首帧外）FOCUS_FAR 按/放 → 稳定约 400 ms → 半按 + 全按快门 → 等 1.2–2.0 s。
   - 用户按 MENU 立即中止并释放所有按下态；结束恢复设置，`dof_phase=0`。
   - 每步 `mp_trace_f("dof*",…)` 留痕。
   - 改 `v7_menu_data.c:1313` 文案。
4. 离线：`tests\run_all_tests.py`、`build_ui_artifacts.py`（`--define A7_LUT_MENU --define LB_RESIDENT --define LB_WATCH --define A7_DOF_BRACKET`），检查 `DT_RELCOUNT=0`、无 RWX。
5. QEMU：`try_build.sh` 跑，看 `~/emu/run-*/serial.log` 的 `dof*` trace 无崩溃、菜单自动关闭、N 帧状态机收尾。
6. 向用户汇报，说明：模拟器无镜头马达，对焦步幅需真机微调；回滚靠 `.good` + boot-guard。**等用户明确授权**再用 `tools/deploy_so.py` 部署。

## 8. 沟通约定
全程简体中文、简短；每次回复末尾附 1–2 行「跳过/未验证项与风险」。用户不懂复杂相机操作，步骤要极简。
