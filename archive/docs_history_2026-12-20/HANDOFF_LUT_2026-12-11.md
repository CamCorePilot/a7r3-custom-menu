# 移交文件：A7R III 自定义菜单 + 硬件 LUT（2026-12-11 下午，用户因额度暂停）

先读这个文件，再按需读：`LUT_EVAL.md`（研究全过程，第 14 节最新）、`LUT_RUNBOOK.md`（每轮给用户的步骤）、`ROUND3_PLAN.md`、
记忆目录 `%USERPROFILE%\.claude\projects\C--Claude-document-a7r3-fw-v310\memory\`（先读 `MEMORY.md` 索引，里面有构建/模拟器命令、相机连接方法、各阶段结论）。

## 0. 一句话现状
**硬件 3D LUT 可以用于照片了**：在相机里常驻一个子进程，盯着相机自己的写表动作，相机一写完就把我们的表写回去，
用户实拍 13 张（单张 + 连拍，RAW+JPEG）**全部整张偏红**，目测无接缝。RAW 感光数据不受影响（正常），JPEG 和 ARW 内嵌 1616×1080 预览都红。
目前写的只是「整张均匀红」测试表，还不是真正的调色表。

## 1. 硬性规则（用户定的，务必遵守）
- 回复用中文、简短；回复末尾用 1～2 行说明「跳过了什么 / 没验证什么」。
- **不要自己动实体相机**，除非用户已插好 USB 并明确说「开始 / 可以装 / 插好了」；每一步相机操作先说明再做。用户不会用相机，步骤必须极简。
  用户说过：模拟器能验证的，不要叫他上机测。
- 不要碰 `graphics.c` / `lean_view.c` 里的 create/observe/destroy 生命周期代码（与 `build/round2-backup/graphics.c.gfx22` 一致）。
  新增 api 调用时同步 `tools/preview/harness.c` 与 `preview.py`。
- **不要用 opencode，也不要用本地 LM Studio 模型**。网页查询用用户的 ego-browser（`ego-browser nodejs <<'EOF' ... task.finish({keep: []}) EOF`），不要 WebSearch / 多智能体。
- 用户在 Pro 额度，省 token：别 `ls` 项目根目录（几百个临时文件），输出要截断（`cut -c1-150 | head`）。
- PowerShell 命令给用户时放进单独的 `powershell` 代码块。用户已明确**不要**「用其它相机参数替换 LUT」的方案（别再提）。

## 2. 项目与环境
- 根目录 `C:\Claude document\a7r3_fw_v310`（非 git）。源码 `src/a7r3-native-ui/menu-ui/`，宿主测试 `src/a7r3-native-ui/tests/`。
- Windows + Git Bash + PowerShell，Python 用 `.\.venv\Scripts\python.exe`；zig 0.17.1 在 `tools/zig/...`；模拟器在 WSL2 Ubuntu 用户 `a7r3`（`/home/a7r3/a7r3proj` 就是同一个项目目录）。
- UI 限制：只用 `GEN_Label`（槽位顺序 = z 序），共 42 个标签、14 个字体记录（用了 13 个），**标签文本 ≤ 63 字节**（本轮发现并修了一个 69 字节的）。

## 3. 构建 / 测试命令
```bash
R="C:/Claude document/a7r3_fw_v310"; cd "$R"
export ZIG_GLOBAL_CACHE_DIR="$R/build/zig-cache" ZIG_LOCAL_CACHE_DIR="$R/build/ztmp-l"
.venv/Scripts/python.exe src/a7r3-native-ui/scripts/build_ui_artifacts.py \
  --fw-root "$R/unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha7_unpacked" \
  --zig "$R/tools/zig/zig-x86_64-windows-0.17.1/zig.exe" --out-dir "$R/build/NAME" [--define X ...]
```
- 干净正式版 = 不带 define：`build/ui-v7gfx30`（含创意风格修复，模拟器标准测试 4/4 通过）。
- 当前测试版 `build/ui-v7gfx29-tint6`：`--define A7_LUT_BLIND --define LB_TINT --define LB_NOKICK --define LB_TINT2 --define LB_RESIDENT --define LB_WATCH`。
  模拟器自测版再加 `LB_WATCH_SELFTEST LB_WATCH_SLEEP_US=1000 LB_FB_US=60000000u`（模拟「相机重写表」，看盯梢能否写回）。
- 宿主单测：`zig cc -Wall -Wextra [-DLB_TINT -DLB_NOKICK -DLB_TINT2] -I menu-ui tests/test_lut_blind.c menu-ui/lut_blind.c`（5 种宏组合都通过）。
- 模拟器：`MSYS_NO_PATHCONV=1 wsl.exe -d Ubuntu -u a7r3 -- bash /home/a7r3/a7r3proj/tools/emu/try_build.sh NAME BUILD_DIR m wait:50 wait:50 wait:60 ...`
  （`m` = MENU 键；`wait:N` = 真实 N 秒；一次约 5～9 分钟，放后台，用 PowerShell 轮询日志里的 `screenshots:` 行判断结束）。
  看结果：`build/tmp/q.sh NAME "EMU> T [0-9.]+ (lut[a-z0-9]*) " 80`；崩溃看 `build/tmp/tails.sh NAME 30`、`regs.sh NAME`。
  模拟器里时间尺度不真实（客户机慢、MMIO 快），只看逻辑。

## 4. 相机现状（重要）
- 相机里装的是 **tint6 测试版**（sha1 `38a08b70b22c9a312d1d6568055f1ba2547ebd53`，2026-12-11 15:31 装）。开机后**第一次按 MENU 会跑红色测试**：
  约 20 秒写红 → 底部提示「红色偏色保留中…」→ 起一个常驻盯梢子进程（20 分钟后自己退出，重启即清除）。不按 MENU 它什么都不做。
- 相机上的 `.good` 备份仍是很旧的 gfx3。**用户还没回答「要不要把相机装回正式版 gfx30」**。
- 相机最后一次在电脑上是已连接状态（USB `VID_054C&PID_0BFF`），记录文件 `/tmp/a7r_trace.txt` **每次开机清空**，本轮拍照时的盯梢事件记录已丢（见 §7）。
- 部署：`tools/a7r_replace_so.py liba7r_menu_product_v21.so <本地.so>`（写 `.new`、校验 SHA-1、改名、置 `/tmp/a7r_menu_ok`、重启）。
  **第一次 USB 连接几乎总失败**（日志 `dumps/s1/out.log` 出现 `FATAL USB error ... Win32 error 22`），脚本要 6 分钟才放弃。
  做法：PowerShell 里起进程，每 5 秒看 `out.log` 是否多出 FATAL，出现就 `taskkill /F /T /PID` 再重试（通常第 2 次成功）。取记录同理：
  `tools\svc\pull_trace.py LOCALNAME [REMOTE]`（输出到 `dumps/s1/LOCALNAME`）。
- 用户拔 USB 才能按相机按键；USB 连着又长时间不动，相机会**黑屏休眠，USB 设备从 Windows 消失**（要半按快门唤醒、重插线，严重时只能重启 = 记录丢）。
  所以：拍完要**立刻**取记录，期间让用户半按快门保持唤醒。

## 5. LUT 技术事实（已验证）
- CamCore 3D LUT：5×9×9 = 405 点，每点一个 32 位字 `((Y&0x7F)<<16)|((Cb&0x7F)<<8)|(Cr&0x7F)`（有符号 7 位）。
  高字节 = Y，中 = Cb（+ 偏蓝），低 = Cr（+ 偏红）。出厂表近似恒等。点到寄存器的排列表在 `av-cam.bin` VA `0x63e5e16e`（`src/a7r3-creative-look-lut/src/sony_lut/camcore_lut.py` 有编码/解码/分 bank）。
- 写法（和 RTOS 一样）：`base+0x15d40 ← 1`；把 8 段拷到 `base+0x17000/0x17200/0x17300/0x17400/0x17500/0x17600/0x17700/0x17800`
  （长度 300/240/240/192/200/160/160/128 字节，共 1620）；`base+0x15d40 ← 0`。实例基址 `0xF3000000`、`0xF3100000`（都写）。
  Linux 侧用 `/dev/mem`（O_SYNC）`mmap2` base+0x15000 起 3 页；窗口**只写不可读**（读回是常量），没法回读校验。
- 相机在以下时刻会自己重写这张表：改创意风格、**每次拍摄处理开始（连拍中间几张可能不写）**。取景（预览）是实时读表的，所以写完立刻变色。
- 拍摄处理是**竖条带**（边界约在宽度 25% 和 52%），条带从左到右，每条从上到下；表在哪一刻被改成红，之后处理到的像素才红。
  100 ms 补写的版本（tint5）因此照片只有一部分红（`photos` 旧 11 张的分析在 `LUT_EVAL.md` §14）。
- ARW 的 SR2 里只有 13 个风格的参数，**没有 405 点表**（相机运行时按风格参数算表）；表指针在参数对象 +0xe4（`CamCoreLutUpdate` 0x63bcf92c，调用者 0x63bd0196 / 0x63db21a2）。
- 创意风格（proc 40）：相机拒绝「风格盒」的值（96 等），菜单里选项已裁成 13 个。

## 6. 实验时间线（相机上做过的）
S1 只读探测 → S2 盲写（写入有效、颜色含义）→ tint/tint3/tint4（取景红、拍照红消失）→ tint5（常驻 100 ms 补写：照片部分红、条带）
→ **tint6（盯梢门寄存器 `+0x15d40`，相机写完立刻补写 + 20 ms 保底）：13 张全红**。
本轮 tint6 的 13 张照片在 `photos/DSC00511–523`（511–516 单张，517–520 单张，521–523 连拍）；对照图 `build/round3/photos/contact7.png`、`topleft7.png`。
定量：13 张平均「红度」31–33，彼此差 ≤2；目测整张均匀。旧的 11 张（500–510，tint5）已被用户移走。
**注意**：到底是「门寄存器盯梢」起作用还是「20 ms 保底」起作用，**没有证据**（记录丢了）。倾向于前者（保底的话应有 0～1/3 条带宽度的随机漏红，13 张里一张都没有）。

## 7. 代码位置
- `menu-ui/product.c`：`#ifdef A7_LUT_BLIND` 块（脚本步骤、`lb_run` 子进程写表、`LB_WATCH` 盯梢子进程 `lb_watch_child` / `lb_watch_tick`、事件经共享页回传到 trace）。
  `lut_blind.c/.h`：测试脚本状态机；`lut_probe.c/.h`：只读探测。trace 标签：`lutwk`（子进程 pid/时钟）`lutwg`（门寄存器回读 1/0）
  `lutwt`（相机写表事件：时间、持续微秒、实例<<28|轮询次数）`lutwh`（轮询数、保底写次数、事件数|最长写入微秒<<16）`lutkp`（心跳）。
- **坑（已修）**：`tsc()` 只设 r0–r2，`wait4`（4 个参数）用它会让内核往 r3 垃圾地址写 72 字节 → 栈被清零、PC=0 崩溃。现在用 `wait4_()`。
  新增原始系统调用先查参数个数（详见记忆 `reference-raw-syscall-wait4-gotcha.md`）。之前「采样循环让模拟器卡死」多半也是它。
- 照片分析：`tools/lut/photo_map.py 文件夹 [格数X 格数Y]`（需要集里有一张未染色的作基线；全红的一批要换办法）。
- 只读/寄存器解析：`tools/lut/read_survey.py`。

## 8. 下一步建议（按优先级，用户尚未选）
1. **先问用户**：把相机装回正式版 `build/ui-v7gfx30`（需要插 USB + 他说「可以装」），还是再保留 tint6 做一轮拿记录。
2. （可选）**补拿盯梢事件记录**证明门寄存器路线：重新按 MENU → 拍 6 单张 + 连拍 → **立刻**插 USB 取 `lut_trace`（半按快门保持唤醒），
   看 `lutwg`（门寄存器能否回读）和 `lutwt`（每次拍摄是否有事件、持续多久、哪个实例）。
3. **S0b：真正的调色表写入**：用 `camcore_lut.py` 的 `encode_lut_405` / 排列表把 405 点按相机顺序写入；先在模拟器里用寄存器文件回读验证，
   再做暖/冷等简单 look，真机拍照对比。
4. **产品化盯梢**：现在是测试脚本结束后才启动、空转轮询（`sched_yield`，nice 19，20 分钟自毁）。产品版要：开机即驻留、可开关、
   省电（用快门键事件开窗而不是一直空转，快门键 id 未确认，`hk0/s21/key` trace 里有候选如 `0x1507004a/4b`，要实测）、
   与创意风格切换/录像模式的交互、菜单里加 LUT 预设项（持久化）。
5. 其它遗留：`v7_screen.c` 旧页签名称、WP6、景深合成未评估、13 个菜单项没有日文原文（名称是我的理解）。

## 9. 本轮已写入的文档/记忆
`LUT_EVAL.md` §14、`LUT_RUNBOOK.md` 第六、七轮、记忆 `project-lut-evaluation.md`（含各轮结论）、`reference-raw-syscall-wait4-gotcha.md`、`reference-build-and-emulator-commands.md`。
