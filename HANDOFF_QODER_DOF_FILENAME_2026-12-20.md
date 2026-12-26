# Qoder 移交｜A7R III 3.10 景深包围自动命名

更新于 2026-12-20。后续统一从 **C:\Antigravity document\a7r3_fw_v310** 打开项目。旧 Codex 副本已停用。本文记录当前进度，不构成真机操作授权。

## 接手先看

目标是让用户在电脑上按文件名识别景深包围组。保留普通照片的原厂命名和连续编号，支持原厂、固定 DOF、按组 D01～D99 三种模式。例如 D01 本身就是完整的三字符前缀。固定 DOF 与 D01 是两种选择，不能把 DOF 和两位组号同时塞进原厂三字符字段。机内回放分组不能替代文件命名。

**离线逻辑已经通过，真实改名未接通。** 当前主项目没有合入实验版。先不连相机，不操作 USB、存储卡，不部署、不刷机。保留 v8.1-fix1 和定稿景深驱动。无需重跑八阶段任务。

## 文件位置

以下相对路径均从本 MD 所在目录出发。实验室也在 Antigravity document 下，保留原位以免破坏构建脚本的相对路径。

- [原项目 v8.1-fix1 说明](V8_1_FIX1_REVIEW.md) 和 [闭环包围定稿](HANDOFF_DOF_SWH_FINAL_2026-12-20.md)。保留 A7_DOF_SWH，中心首张手动触发，近远两侧自动拍摄并回中。不要切换到旧 BRACKET 分支。
- [实验代码目录](../a7r3-dof-filename-lab/experimental/src/a7r3-native-ui/menu-ui/) 下的 dof_name.c/.h 是命名状态机，dof_menu.c/.h 是菜单适配，product.c 是包围流程接入点。实验室根目录简记为 LAB。
- [最新原厂接口研究](../a7r3-dof-filename-lab/acceptance/PREFIX_TIMING_REVIEW.md)、[静态证据](../a7r3-dof-filename-lab/acceptance/prefix_evidence.txt)、[只读复核脚本](../a7r3-dof-filename-lab/acceptance/inspect_prefix.py)。
- [独立验收发现](../a7r3-dof-filename-lab/acceptance/ACCEPTANCE.md) 是修复前的问题清单。[修复后测试](../a7r3-dof-filename-lab/acceptance/after_fix.log) 和 [最新实验构建](../a7r3-dof-filename-lab/acceptance/fixed_arm/) 优先于 LAB/FINAL_REPORT.md、LAB/build 和旧的 27 例报告。最新实验主库大小 173472 字节。勿部署。
- [社区源码](../a7r3-ram-extension-menu/src/modules/a7r3_focus_bracket.c) 仅供对照。其分组处理影响回放，不会实现本任务的文件前缀。

## 已验证的成果与边界

八阶段监督任务正常结束。独立验收后又修了一轮，Windows 宿主与 QEMU ARM virt 均跑通 32 例。用例在 [name_cases.c](../a7r3-dof-filename-lab/experimental/tests/name_cases.c)。QEMU 执行的是命名逻辑和模拟后端，没有执行索尼完整存储服务。ARM 编译和菜单禁用测试通过也不代表真实改名可用。

1. dn_enable 使用 DOF，dn_enable_numbered 请求 D01～D99。零张取消复用组号，新组清零张数，实拍确认后才消耗组号。测试覆盖第 100 组回到 D01。
2. 校验预期前缀与流水号，支持裸名称及 ARW/JPG/JPEG，拒绝错误前缀和末尾单点。编号不符或到 9999 时尝试恢复原前缀并锁定，区分 DN_ELOCK 与 DN_RANGE。模拟后端成功恢复不能保证真实后端也成功。不得自行重置相机编号。
3. **真正缺口**：dof_menu_init 传入空后端，dof_menu_flow_start 恒返 DN_NOBACKEND。ds_request 和 ds_finish 仅以固定事务号 1 调用适配层。没有真实菜单模式选择、逐张 dn_shoot/dn_written 事件、可靠读取原设置或断电恢复存储。不能只改返回码解除禁用。

## 原厂接口与时序证据

索尼[官方说明](https://helpguide.sony.net/ilc/1710/v1/en/contents/TP0001661970.html)支持三字符，设置同时应用于两个卡槽。具体完整文件名、色彩空间差异及编号轮转仍待验证。下列位置为本地 3.10 解包库内虚拟地址，仅作静态复核。

- libObj.so 的 0x85c1dc 附近先取旧值，更新三字节并回读比较。0x85b904、0x85b938 是内部缓冲辅助函数，尚不能当成独立设置 API。
- 0x8680f4 的设置路径先 NotifyDcfFilePrefixToStillPool，再 SetDcfFilePrefix。两路分别处理错误。只见某次返回成功不足以证明所有介质都采用新值。应同时保存原值与默认或自定义状态。
- PreRegisterDcfContentSync、WriteStillAsync、WaitForWriteStillCmp 和写入回调均有证据。0x98afc0 附近回调日志含 errCd、captureId、contentId、pAccessPath。另有完成介质字段。尚未证实路径是否稳定、是否逐文件返回或能否与首张关联。现有 dumps 未找到完整配对日志。
- 当前按键释放、回中结束、固定等待时间均不能证明最后一张已经完成命名。严禁以按键次数代替写入成功。

## 下一轮建议，按优先级

1. **先离线查文件名何时固定。** 追踪预登记、写请求、完成回调中编号及路径的来源。核对前缀读取、默认状态、双目标通知和错误传播。查 WSL 中现有完整相机 QEMU 能否实际启动原厂存储服务，区分静态推断、虚拟板模拟和真实固件运行。无法验证则记录缺少的证据。
2. **补菜单到模拟后端的端到端测试。** 生成器与菜单保持同步。每次包围用唯一事务号，首张前确认切换，逐帧对应拍摄 ID、介质和文件。测试普通拍摄紧邻包围、取消、近端早停、迟到或重复、RAW+JPEG、双卡、慢卡、编号轮转。当前单一 pending 不能证明多文件写入均已完成。
3. **补恢复失败路径。** 测试设置成功但验证失败、恢复写入被拒、回读不符、重启恢复、用户在期间改名前缀。错误时阻止新的自动命名，不能把尝试恢复当作成功。确认无普通照片串组后才考虑启用。
4. 交付更新的测试记录、改动列表和未证实项。任何真实相机验证另行取得用户授权。不要改动正式固件、现有驱动参数、回程、快门音和 Wi-Fi。

## 离线复核入口

从主项目根目录运行 PowerShell，第一条只读解包库。第二组在实验目录运行主机和 ARM virt 回归，会重建测试输出，依赖现有 Zig、WSL 和本机 QEMU。

~~~powershell
& .\.venv\Scripts\python.exe -B ..\a7r3-dof-filename-lab\acceptance\inspect_prefix.py
Push-Location ..\a7r3-dof-filename-lab
try {
    python -B acceptance\check.py
    if ($LASTEXITCODE -ne 0) { throw "离线回归失败" }
} finally {
    Pop-Location
}
~~~

注意 check.py 起始哈希校验针对旧 build 目录，最新版另按 acceptance/fixed_arm/build-manifest.json 对照。QEMU 以 UART 的 NAME_TEST_PASS 和 ELF 哈希验收。历史 PowerShell 链接参数带逗号须整体传参，参考 LAB/supervisor/link07.ps1。不要再使用旧版固定等待并依赖超时退出的脚本。

## 本轮进展（2026-12-20 晚，纯离线）

已按上面"下一轮建议"的第 2、3 项完成，第 1 项做了仿真机可行性实测。**未连相机、未碰 USB 或卡、未部署、未刷机，主项目与定稿驱动未改。**

- **菜单适配层端到端**：实验副本的 `dof_menu.c` 从空壳改为可注入数据源的适配层；不装源时行为与之前完全一致，`menu_check` 三轮禁用保护仍通过。新增 `tests/menu_cases.c` 24 例，经真实适配层覆盖普通拍摄紧邻包围、取消、近端早停、迟到或重复、RAW+JPEG、双卡、慢卡、编号轮转。
- **恢复失败路径**：切换回读不符、恢复写入被拒、恢复回读不符、断电恢复、用户在窗口期间改前缀、错误后阻断新命名，全部有用例。
- **状态机小改**：阶段枚举独立到 `DN_PHASE_BASE=0x100`（此前 `DN_LOCKED` 与 `DN_RANGE` 同为 9）；新增 `dn_check`、`dn_foreign`、`dn_yield`、`dn_drop_pending` 与错误码 `DN_FOREIGN`。
- **验收**：`python -B acceptance/check.py` 全通过；原 32 例宿主与 ARM virt、菜单端到端 24 例宿主与 ARM virt 均 `NAME_TEST_PASS`。
- **新发现硬阻塞**：状态机一次只有一帧在飞，而现有驱动按固定节拍连续拍摄、不等写卡确认。真实接线必须改驱动时序，本轮禁止，因此**保持禁用**。
- **仿真机实测（第 1 项）**：真实固件可冷启动到拍摄界面，卡、镜头、快门都能用（做法见下），但**这台机身在当前仿真模型下无法完成一次静态拍摄**：按下快门后相机卡死在拍摄管线里（界面全黑、MENU 无响应、客户机串口停在约 71.5 秒），与卡、镜头、已试选项都无关。仓库里能跑通拍摄的是 ILCE-7RM4A（E0789/E0819/E0820），它需要的模型修正在这台机身上没有对应实现。**"文件名何时固定"仍然只有静态证据。** 详见 [仿真写卡实测](../a7r3-dof-filename-lab/acceptance/EMU_STILL_PROBE_2026-12-20.md)。
  - 复现要点（原厂输入 + 卡 + 镜头）：`PCIE_CARD_READER=0` 并在 `QEMU_EXTRA` 里直接挂 `-drive if=none,id=a6400-sd,file=<卡>,format=raw`（当前配方的 PCIe 读卡器与它争同一个卡检测位）；`EMOUNT_LENS=fe50f18`（`ilce_7m3` 配方默认不挂镜头）；输入目录用 `inputs-a7m3`（带我们实验模块的目录会接管快门）。
- **前缀设置与读回（真实固件，仿真机，已验证）**：用主机按键驱动原厂菜单 `Setup5 → Set File Name`，把前缀从 `DSC` 改成 `DOF`，落盘后菜单显示 `DOF`，关闭菜单再打开仍是 `DOF`——**设置能写入、能读回**。编辑页预览同时给出文件名构成：sRGB `DOF01234`（3 位前缀 + 5 位流水号）、AdobeRGB `_DOF1234`（下划线 + 3 位前缀 + 4 位流水号，总长 8）。这回答了此前"3+5 还是 4 位"的争议。**两个卡槽是否同时生效仍未证实**（需要一次真实拍摄或内部探针）。详见 [前缀设置与读回实测](../a7r3-dof-filename-lab/acceptance/PREFIX_SET_PROBE_2026-12-20.md)。
- **前缀在相机里存了几份（只读内存探针）**：诊断构建里加了只读探针（`menu-ui/prefix_probe.c`，仅 `A7_PFX_PROBE`），扫可写内存里 3 字符前缀的全部拷贝。实测：改设置前 `DSC` 有 2–3 份；把前缀改成 `QZX` 后，`QZX` 出现 **2 份**，形状与之前一一对应（一份是"长度/标志 + 字符串"的小缓冲，一份在带指针的结构体里），**两份会一起变**。这更像"一个设置 + 两处存储"，而不是"每个卡槽各存一份"。详见 [前缀设置与读回实测](../a7r3-dof-filename-lab/acceptance/PREFIX_SET_PROBE_2026-12-20.md)。
- **继续攻第二张卡（未成，2026-12-21）**：`mmc_drv.ko` 的 `mcmnd_core_getmmccddata` 按介质读 MODEREAD 两个位（slot1=bit 24，slot2=bit 26）；客户机认 4 个槽，用本地 `a6400-sd` 时只挂载 ID 0，从没尝试挂载 slot 2。改走 PCIe 读卡器通道试了三种配置：`0x8750+0x8751`（7RM4A 契约，本机身驱动只认 1217:8520，`Legacy_ops is NULL`，读不了）、`0x8520`（绑定对但无卡探测、挂载重试四次失败）、`0x8520 + MISCREG=1`（同上）。"两张卡各存一份前缀"的对照仍未做成，再往下需改 QEMU 机器模型并重编。**已按用户决定收工。**
- **参考产物未动**：`acceptance/fixed_arm` 四份产物哈希与清单一致（主库 173472 字节）。新实验库另编到 `experimental/tmp/arm_v2`（177308 字节），**未部署**。
- **详细记录**：[菜单适配层端到端与恢复失败路径](../a7r3-dof-filename-lab/acceptance/MENU_ADAPTER_E2E_2026-12-20.md)。


