# Qoder 回交｜v8.2 虚拟卡拍摄 与 定时 B 门接线（最终版，2026-12-22）

承接 `HANDOFF_QODER_V82_CARD_BULB_2026-12-22.md` 的两项任务。**全程离线**：未连接相机、未调用真机服务、未触 USB、未部署、未刷机。历史移交文件未改动。

> **本轮收口边界（用户 2026-12-22 决定）**
> - 任务 A 在"优先卡槽切到插槽 2"后已经让机身认到卡（UI 卡图标/剩余张数都指向插槽 2），但按快门后依然写不出照片。进一步核查证实：**卡在拍摄链路是 A7R III 3.10 在当前 QEMU 机型模型下的已知建模缺口**（Codex 在 `../a7r3-dof-filename-lab/acceptance/EMU_STILL_PROBE_2026-12-20.md` 已测 13 轮得出相同结论，不挂卡也停在约 71.4 s）。
> - 用户明确指示：**立刻停止修虚拟机、按现状收口写移交**。因此没有再为 A7R III 移植 7RM4A 的 CAIF/AIF 模型修正，也没有改跑其它机身机型。DOF 自动命名的"真实拍摄落盘"端到端验证随之**未完成**（见 §4.6，明确列出已有什么证据、缺什么，绝不拿模拟源冒充）。
> - 任务 B（定时 B 门）代码、菜单、宿主/裸机/离线构建验证**全部完成并通过**，默认关；真机/整机曝光行为未验证（见 §3.3 与 §3.4 的重点风险，建议 Codex 验收时重点审 §3.4 的三条代码级风险）。

---

## 0. 验收速览与防误用警告

| 项 | 状态 | 入口 / 产物 |
| --- | --- | --- |
| 任务 B：定时 B 门（代码 + 菜单 + 测试） | **已完成离线闭环**，默认关；真机行为未验证 | 正式构建目录 `build/v82-offline/`，`src/v82/scripts/verify_v82.ps1`（rc=0） |
| 任务 A：虚拟卡拍摄出片 | **未完成**（QEMU 机型建模缺口，非我们模块代码问题） | 本轮新增的认卡/键位/写卡证据见 §4，供 Codex 复核与关闭任务 A 仿真路线 |
| 任务 A：DOF 自动命名真实落盘验证 | **未完成**（受上一条阻塞） | 已有证据边界见 §4.6 |

**防误用警告（重要）**：
- `build/v82-probe-slot2/liba7r_menu_product_v21.so` 是**诊断探针构建**（定义了 `A7_V82_PROBE` 和 `A7_V82_PROBE_SLOT=1`），启动时会在客户机里执行 `pm_set(197,1)` 修改机身「优先卡槽」设置。**绝对不要把它部署到真机。**
- 正式离线验证构建是 **`build/v82-offline/`**（`verify_v82.ps1` 产出），**不含 `A7_V82_PROBE`**，不会改优先卡槽，也不含任何 `pm_set` 卡槽改动。
- `pm_set(197,1)` **没有进产品逻辑**。产品化是否改「优先卡槽」需要另行决定；如果只是手动在模拟器里测，直接在原厂菜单把「优先卡槽」改成插槽 2 即可达到同样效果。

---

## 1. 基线、回滚与未触碰项

- 改动前备份完好：
  - `build/v82-offline-baseline/`：主库 180500 B，SHA256 `5c0808ce8130798efc7d4ce7b36c193b3629eb770af5a7af0314fc1350021bf5`（与移交一致）。
  - `backups/v82-src-baseline-20261222/`：`src/v82` 源码快照。
  - `backups/v71-test1-abba41ce1a44.zip`（真机 v7.1 回滚包）：未改动。
- 真机仍为 v7.1 测试版；本次会话结束时 WSL 内**没有任何残留 `qemu-system` 进程**（`pgrep -af qemu-system` 返回 rc=1）。
- 历史移交 MD 未改动；本文件覆盖的是我自己先前那版《回交》草稿。

---

## 2. 改动文件清单

### 2.1 项目内源码与脚本（`src/v82`）

| 文件 | 改动 |
| --- | --- |
| `src/v82/menu-ui/product.c` | ① 任务 B：`#ifdef A7_TIMED_BULB` 代码块在 `product.c:524-616`；`v7_write_opt` 钩子 `product.c:933-934`；`DOF_ALIVE()` 宏 `product.c:1338-1339`；`timer_callback` 调 `tb_tick()`（约 `product.c:1961`）；`input_hook` 开头调 `tb_hook_poll()`（约 `product.c:2048`）；顶部声明在 `product.c:33-39`。② 任务 A 诊断：`#ifdef A7_V82_PROBE` 的 `v82_probe_tick`（`product.c:1502-1515`，调用点在 `1938-1939`），**不进默认构建**。 |
| `src/v82/menu-ui/timed_bulb.h` / `timed_bulb.c` | 新增纯逻辑：`tb_preset_seconds` / `tb_resolve_seconds` / `tb_arm_check`，预置 `{45,60,90,120,180,240,300,600}`。 |
| `src/v82/menu-ui/v7_menu_data.c` / `.h` | 系统类新增第 6 组「B门定时」（`{"B门定时",208,2}`）；新增项 idx 208「定时B门」（10 个选项）、idx 209「自定义秒数」（1..600 秒）；`V7_GROUP_COUNT` 26→27、`V7_ITEM_COUNT` 208→210、`V7_OPTION_COUNT` 605→1215。 |
| `src/v82/menu-ui/graphics.c` | `_Static_assert(V7_ITEM_COUNT == 210, ...)` 同步。 |
| `src/v82/tests/test_timed_bulb.c` | 新增宿主测试（已加入 `run_all_tests.py`，`tests.log` 中 `[PASS] test_timed_bulb`）。 |
| `src/v82/tests/test_v7_menu_data.c` | 断言同步（27 组 / 210 项 / 9 个 EXT）。**注意它不在自动脚本里**，本轮手动重编重跑通过（见 §3.2）。 |
| `src/v82/tests/run_all_tests.py` | 加入 `test_timed_bulb`。 |
| `src/v82/scripts/build_ui_artifacts.py` | `mp_sources` 加入 `timed_bulb.c`。 |
| `src/v82/scripts/verify_v82.ps1` | 构建命令追加 `--define A7_TIMED_BULB`（原本就有 `--define A7_DOF_SWH`）。 |

### 2.2 项目外的模拟器测试脚本（仅测试基建，向后兼容）

文件：`C:\Antigravity document\a7r3-dof-filename-lab\acceptance\emu_still_test.py`
- 新增环境变量 `EMU_QEXTRA`（默认空）：追加到 `QEMU_EXTRA` 末尾，用于传 `-global cxd90045-campig.iif1-model=on` 等额外参数。
- 新增环境变量 `EMU_KEEPALIVE`（默认空，格式 `"key:hold_ms:interval_s"`）：在按下 `spc` 后的 `EMU_WAIT` 等待期间每隔 `interval_s` 墙钟发送一次指定键。
- **不设这两个变量时行为与原版完全一致**。注意：本轮用 `h` 当保活键是**无效的**（原因见 §4.3），以后若再用该功能，在 A7R III 机身上应传 `s`（真半按）或方向键（如 `up:100:30`）。

### 2.3 `tmp_tools/` 下的临时脚本与证据（不影响产品代码）

- 运行脚本：`run_v82_probe_slot2.sh`（65 s）、`run_v82_probe_slot2_long.sh`（600 s）、`run_v82_probe_slot2_still.sh`（still 选项，已中止）、`run_v82_probe_slot2_keepalive.sh`（最终保活轮）。
- 检查脚本：`inspect_keepalive*.sh`、`inspect_argv.sh`、`inspect_72s.sh`、`inspect_mmc*.py` 等。
- 证据副本：`tmp_tools/ka_shots/{01_ui,02_h,03_spc,post_m}.png`（最终保活轮截图）、`tmp_tools/run_v82_probe_slot2_keepalive.log`、`tmp_tools/verify_v82_final.log`。

---

## 3. 任务 B：定时 B 门

### 3.1 实现与接线（`A7_TIMED_BULB`，默认关）

- **菜单**：`系统 → B门定时`：
  - `定时B门`（idx 208，options 起始 605，共 10 项）：关 / 45 / 60 / 90 / 120 / 180 / 240 / 300 / 600 秒 / 自定义。选项索引 0 = 关，1..8 固定预置，9 = 自定义（`TB_OPT_CUSTOM`）。
  - `自定义秒数`（idx 209，options 起始 615，共 600 项）：1 秒..600 秒（`tb_custom()` = `a7_v7_value[si] + 1`，并做 0..599 边界保护）。
- **纯逻辑**（`timed_bulb.c`，宿主单测）：`tb_preset_seconds` / `tb_resolve_seconds` / `tb_arm_check`（1..600 范围校验）。
- **`product.c` 接线**（`product.c:524-616`）：
  - `v7_write_opt`：`if(idx==tb_item())cand=tb_menu_set(cand);`。
  - `tb_menu_set(opt)`：关 → 非 IDLE 时 `cg_poll(&gate,now,1)` 请求取消并返回 `TB_OPT_OFF`；选时长 → 若已 ARMED 先解除，再 `cg_arm(&gate,&tb_ops,sec)`（失败返回 `TB_OPT_OFF` 并在串口留 `tbe` trace）。与景深包围共用同一个 `gate`（`CG_DOF` 时 `cg_arm` 返回 `DN_BUSY`，互斥成立）。
  - `tb_ops`（`timed_ops`）：
    - `bulb_ready`（`tb_bulb_ready`）：`getExposureModeActVal()==4`（M 档）。
    - `hold`（`tb_hold`）：`ds_key(DS_KEY_S1,1)` + `ds_key(DS_KEY_S2,1)`（InfraInput 邮箱 BLE 注入，`DS_KEY_S1/S2` = `0x1c000004/5`，复用 `ds_key`，因此**要求同时定义 `A7_DOF_SWH`**；`verify_v82.ps1` 已定义）。
    - `release`（`tb_release`）：`ds_key(S2,0)` + `ds_key(S1,0)`。
    - `released`（`tb_released`）：`captureStatus()==0`。
    - 符号解析（`tb_resolve`）：先 `dlsym(0, ...)`，失败回退 `dl_iterate_phdr` 拿 viewUnified2 基址 + 偏移（`captureStatus` = `0x3ce6e1`，符号名 `_ZN28CmnViewModelWrpStlRecCapture13captureStatusEv`；`getExposureModeActVal` = `0x3a0af1`，符号名 `_ZN33CmnViewModelWrpCameraExposureMode21getExposureModeActValEv`）。两者已在本地 `viewUnified2.so` 的 `.dynsym` 核对过。
  - `tb_tick()`（每 100 ms，`timer_callback` 里 `ds_tick()` 后调用）：
    - `CG_IDLE`：清去抖计数；若刚结束一轮（`tb_busy`）且菜单仍为非关档，调 `tb_rearm()` 重新布防（"档位常驻"语义）。
    - 非 IDLE：读 `clock_gettime(CLOCK_MONOTONIC)`（syscall 263）毫秒作为 `now_ms`；`stop_requested` 或 `lp_closed(&s.power)` → `cg_poll(cancel=1)`。
    - 物理快门检测：`GetPhyKeyStatus(0x1f4/0xa7)`，与 `ds`/`db` 相同的 `rc==0` 判按下约定，连续 2 拍 down 去抖，仅在 `tb_dn==2` 触发一次：ARMED → `cg_press`（开始），EXPOSING → `cg_press`（`cg_press` 内部转 `cg_poll(cancel=1)` 提前结束）。随后 `cg_poll(now,0)` 推进到点释放。
  - 调度存活：`A7_TIMED_BULB` 下 `DOF_ALIVE()` 为 `(ds_phase!=0||gate.state!=CG_IDLE)`，菜单关闭后仍保持 100 ms 节拍直到释放完成。`input_hook` 开头调 `tb_hook_poll()` 作为输入事件兜底推进。
  - 与第 37 项 `A7_BULB14` 完全独立、无代码耦合。注入键（BLE 通道）与物理键（`GetPhyKeyStatus`）是两条通道，程序注入不会误触物理边沿检测。

### 3.2 离线验证结果（最终复核，2026-12-22）

最后一次运行 `powershell -NoProfile -ExecutionPolicy Bypass -File src/v82/scripts/verify_v82.ps1`：**rc = 0**（日志 `tmp_tools/verify_v82_final.log`）：

- ARM 构建（`build/v82-offline/`）：

| 产物 | 大小 | SHA256（完整） |
| --- | --- | --- |
| `liba7r_menu_product_v21.so` | 199492 B | `ce24a690b836c620667ef00a6d2b7c411aee408edd1082c7cc993ac149241a54` |
| `scene-current.elf` | 62432 B | `5065591cba822c634f405ecd80ae6ba17c70ac92125badf762c416634d70f377`（与基线一致） |
| `libproBC.so` | 3480 B | `a30cf1b3267274ded4ba3ddf3b879e0d1fc8c3823c4988c01ab87d0295e58b9c` |
| `libproFA.so` | 61688 B | `29e470328121f6e3e7421ba24c396a0759bb1a7e0c45190d4a1d153fa70caed9` |
- `gate.elf` SHA256 `269f3f64c28a4d318b1adb79c640a0fb5bfff59657da7722e7dcd9e38624c7bd`，ARM virt 裸机输出 **`NAME_TEST_PASS`**（`test_capture.c` 与 `menu_cases.c` 的 24+ 菜单/门控/互斥/超时用例通过）。
- 宿主 C11 + Python 套件全 PASS（`build/v82-offline/tests.log`），含新增 `test_timed_bulb: ok` 与 `test_bulb14: ok`。
- 手动单独编译运行 `test_v7_menu_data`（`cc -std=c11 -O1`）通过，输出：`v7_menu_data ok: 5 cats, 27 groups, 210 items (123 enum, 78 action, 9 EXT), 1215 options, 9 quick`。
- 整机冒烟（先前完成）：`build/v82-offline` 装进 `inputs-v82sm1797908154` 冷启动成功，心跳 `hb` / `w5boot` / `b14b 00000000 00000025` 正常，快照 `~/emu/snap/smv82sm1797908154.qcow2`。新增菜单项未破坏模块链启动。

### 3.3 未验证项（社区语义 / 真机行为）

- 模拟器里没有 BULB 模式按键路径（模式转盘数字键只对 A7C 机型生效，见 §4.3），所以**整机 BULB 曝光验证一次也没做过**。
- `hold()` 注入 BLE S1/S2 后用户松开实体快门，曝光能否继续、`release()` 能否结束同一次曝光：未验证（社区依赖内核 S2 阻断）。
- `captureStatus()` 返回 0 = 空闲、`getExposureModeActVal()` 返回 4 = M：来自社区代码与 `ds` 既有用法，未在真机核对。
- 真正的 BULB 判定（快门数据 `0xFFFF`）未接入：目前 `bulb_ready` 只判 `M` 档，**M 档非 BULB（如 15"）也会进入定时逻辑**。

### 3.4 给 Codex 的三条代码级风险（本轮收口核对新发现，未改代码以保留上述已验证哈希）

1. **缺少 `ds`/`db` 都有的"布防后 2 秒屏蔽"（post-arm blanking）**
   - 对比：`ds`（`product.c:417` 的 `if(ds_t>=20u)`）和 `db`（`product.c:734` 的 `if(db_t<20u)`）都在布防后的前 20 拍（2 s）**只采样不触发**，专门避开菜单关闭瞬态/残余按键造成的假触发。
   - `tb_tick`（`product.c:603-612`）**没有 2 s 保护**，布防后下一拍（100 ms）就开始判 `down` 并在 `tb_dn==2` 时立即 `cg_press`。
   - 另外 `0x1f4` 注释标为 `KEY_TACT_FOCUS`（S1 半按对焦线，`product.c:722`），`0xa7` 是 `KEY_TACT_CAP`（全按）。`tb` 把两条线一起判 down，意味着**用户半按对焦也可能直接启动定时 B 门**；而 `ds`/`db` 都是在**松开边沿**（先 down≥2 再松开）触发，避开对焦半按与抖动。建议 Codex 决定：是否改为只对 `0xa7` 全按、并加 2 s 布防屏蔽、或与 `ds`/`db` 一样改为松开沿触发。
2. **`CG_RELEASING` 没有超时/强制取消出口，可能永久卡死并阻塞 DOF**
   - `src/v82/menu-ui/capture_gate.c:53-56`：进入 `CG_RELEASING` 后，只要 `release()` 非 0 或 `released()!=1`（例如 `captureStatus` 符号没解析到返回 -1，或真机返回语义不是 0），就一直 `return DN_BUSY`，**即使传 `cancel=1` 也不会退出 `CG_RELEASING`**（`cancel` 只作用于 `CG_ARMED`/`CG_EXPOSING`）。
   - 后果：菜单拨回「关」也清不掉 `CG_RELEASING`；`DOF_ALIVE()` 因 `gate.state!=CG_IDLE` 永远保 100 ms 定时器；同时与景深包围共用的 `gate` 被永久占用，DOF 也被锁死。建议加释放超时（例如 RELEASING 超过若干秒强制回 IDLE 并留 trace）。
3. **`A7_TIMED_BULB` 单独开启而不开 `A7_DOF_SWH` 会编译失败**
   - `tb_hold`/`tb_release` 调用的 `ds_key` 与 `DS_KEY_S1/S2` 定义在 `#ifdef A7_DOF_SWH` 内（`product.c`）。`verify_v82.ps1` 同时定义了两者所以没事；若以后裁剪配置需把 `tb` 依赖写成 `defined(A7_TIMED_BULB) && defined(A7_DOF_SWH)` 或调整宏。

---

## 4. 任务 A：虚拟卡拍摄调查（证据全量与边界）

### 4.1 已证实：UI 报 "Slot 1 无卡" 的根因是「优先卡槽 = 插槽 1」指向空的 PCI 槽

- 本地 `a6400-sd` 挂在 `ilce_7m3` 机上时，内核枚举为 `hw_id 0`（串口 `mmc_mmcp_detect_uhs() hw_id:0x0`、`mmca10: p1` 挂载成功），但在**机身 UI 里是「插槽 2」**。
- 原厂设置 `proc 197`（优先卡槽）开机默认 `0` = 插槽 1，对应 PCI 总线读卡器槽（`slot1 Bus type = 1`，`[HW_WRAPPER][ERR] Legacy_ops is NULL!! (hw_id = 1)`，无设备）。
- 用 `v82_probe_tick`（`product.c:1502-1515`）在启动 tick 通过 viewUnified2 manager vtable 调 `pm_get`（slot 3）/ `pm_set`（slot 17）：
  - `197`（优先卡槽）开机 = 0；`199`（双卡记录模式）= 0（标准）；`85`（无卡释放快门）= 0；`196`（文件编号）= 0（系列）；`84` / `55` 的 `pm_get` 返回失败（`0x7fffffff`）。
  - `pm_set(197,1)` 后回读 = 1（插槽 2），串口留 `cpset` trace。
- 效果（`run-v82p21797907245` 及后续所有探针轮）：
  - 按快门**不再弹**「No memory card inserted. Slot 1」。
  - 最终保活轮的截图（`tmp_tools/ka_shots/01_ui.png` → `02_h.png`）直观显示：左上角存储卡图标由 **`1` 变成 `2`**，P 档、彩条实时取景、防抖图标正常。
  - 先前一轮（`v82p21797907245`）OSD 显示 **`2 289`**（插槽 2、剩余 289 张），按 `m`（MENU）仍能打开我们的 v7 菜单（`post_m.png`）。

### 4.2 修正 Codex 12-20 文档的两处事实（都有源码/命令行实证）

Codex 的 `EMU_STILL_PROBE_2026-12-20.md` 有两处描述与当前机器模型/脚本不符，容易误导后续复现：

1. **`ilce_7m3` 配方并没有默认开 `STILL_CAPTURE`**（文档 §1 写"`ilce_7m3` 分支默认 `STILL_CAPTURE=1`"）。
   - 证据：看捕获的真实 QEMU argv（`run-*/qemu_argv.txt`），不加 `EMU_OPTS` 时没有 `still-capture=on`、`zma1-startup/jpeg-fill/jpeg-decode=on`，也没有 `cxd90045-campig.iif1-model=on`（`run-a7r3.sh` 的 `ilce_7m3` 分支只默认开 `CRCDC_MODEL/PCIE_LINKUP/DFE_*/PCIE_*/REAR_CONTROLS/PCIE_CARD_READER/FE_DMAC_POLL/CLKRST_MODEL` 等；`STILL_CAPTURE`/`ZMA1_*` 默认只在 `ilce_7c` / `ilce_7rm4a` 分支开）。
   - 本轮显式传 `EMU_OPTS="STILL_CAPTURE=1 ZMA1_STARTUP=1 ZMA1_JPEG_FILL=1 ZMA1_JPEG_DECODE=1 CAIF_CAPTURE_SYNC=1"` 和 `EMU_QEXTRA="-global cxd90045-campig.iif1-model=on"` 后，argv 中确认有 `-M ...caif-capture-sync=on,still-capture=on`、`-global cxd90014-sa.zma1-startup=on`、`-global cxd90014-sa.zma1-jpeg-fill=on`、`-global cxd90014-sa.zma1-jpeg-decode=on`、`-global cxd90045-campig.iif1-model=on`。
   - 开了这些之后 OSD 快门位置曾显示 `15"`（早先轮为 `30"`）——但因为下一节证明当时按的 `h` 根本无效，**不能把 `15"` 归因于 `h` 半按对焦/测光成功**，只能记录为开启选项/认卡后的界面状态。
2. **卡挂载通道与 MODEREAD 冲突**：`ilce_7m3` 默认 `PCIE_CARD_READER` 开启并带 `pcie-sd0`/`pcie-sd1` 驱动器，`a6400-sd` 与 `pcie-sd0` 争 MODEREAD bit 24（`sony_a6400.c:10083` 直接 `error_report`）。可用挂法是 `PCIE_CARD_READER=0` + `-drive if=none,id=a6400-sd,file=<card.img>,format=raw`（脚本 `CARD_PATH=fx` 分支即此挂法，argv 里虽有空的 `-drive if=none,id=pcie-sd0` 但不带 `file=`，不触发冲突）。

### 4.3 键位映射修正：`H` 在这台机身上根本没接；半按是 `s`，全按是 `spc`

直接核对 QEMU 源码 `~/sony-a6400-qemu-11.1.3/hw/arm/sony_a6400.c`（约 3630–3795 行）：

- `sony_a6400_rear_key` 中 `case Q_KEY_CODE_H:`（3686 行）：**只有 `is_a7c` 为真**时才调 `sony_a6400_shutter_key(Q_KEY_CODE_S, ...)`，否则 `break` 掉**什么都不做**。也就是说 Codex 文档 §1 写的"`H` 映射到机身 S1"在 A7R III 上不成立。
- `case Q_KEY_CODE_S:` 与 `case Q_KEY_CODE_SPC:`（3692 行）都进 `sony_a6400_shutter_key`：
  - `S` → `sony_a6400_shutter_half = down`，驱动 S1 GPIO 拉低（`qemu_set_irq(s1, ...)`）= **S1 半按**。
  - `SPC` → `sony_a6400_shutter_full = down` 并把 S2 IRQ 拉低 = **S1+S2 全按**（松开时 S2 先释放）。
  - 结论：在 A7R III 上，主机键 **`s` 是半按，`spc` 是全按；`h` 完全无效**。
- **直接后果**：本轮及之前所有用 `EMU_KEEPALIVE="h:..."` 做的"保活"，**实际上一次有效按键都没发出去**——相机在 `spc` 之后再没收到任何键输入。这条错误已同步修正到项目记忆里。
- `m`（`Q_KEY_CODE_M`）对应 `front = BIT(2)` 前拨盘/自定义键位锁存（不是 A7C 分支）。数字键 `1..0` 切模式转盘同样只在 `is_a7c` 下生效（3705 行）——这解释了为什么模拟器里按 `1` 切不到 AUTO/M 档，也导致任务 B 在模拟器里进不了 M/BULB。

### 4.4 "停在 ~72 s" 到底是关机、死锁还是仍在曝光？——本轮新证据与未决点

**最终保活轮 `run-v82p2k1797954375`**（探针构建，`EMU_WAIT=1200`、`EMU_KEEPALIVE="h:150:180"`、still-capture 选项全开 + `campig.iif1-model=on`）：

- 时间线（墙钟）：15:46:25 QEMU 起来 → 15:46:49 `wait_ui` 返回 → 15:46:49 发 `h`（无效键）→ 15:47:02 发 `spc`（全按 300 ms）→ 15:50:02 第一次 `h` 保活（180 s 后才第一次发，且本身无效）→ **15:50:23 `serial.log` 最后写入** → 16:07:09 等待结束，发 `m`（MENU）→ 16:07:22 主动 HMP `quit` 退出。
- 客户机串口最后一行时间戳 `[72.178614]`，全是 `AL_EMMC_SEQ ... execute_tuning : Warning : Software Tuning is forbiden for non-HS200 mode`。
- **证明客户机没有断电关机、QEMU 也没死**（推翻了我先前"~72 s = APO 自动关机"的判断，那条记忆也已更正）：
  - `work/emmc-overlay.qcow2` 的修改时间一直到 **16:07**（手动退出那一刻）。
  - `run.out`（8.37 MB）一直到 **16:07** 仍在持续刷 `i2c-transfer` 记录。
  - 真断电后不会再持续 17 分钟写 eMMC 和跑 I2C。
- **但卡没写出任何数据、屏幕再没亮过**：
  - 截图 `03_spc.png` 和 `post_m.png` 都是 972 B 的全黑图，按 `m` 屏幕也没恢复。
  - SD 卡文件 `card.img` 与基准卡 `/home/a7r3/emu/run-fx241/card.img` **逐 512 B 扇区对比：0 个扇区不同**；递归 `mdir` 无 `DCIM`、无任何 JPG/ARW；全镜像扫 JPEG SOI（`FF D8 FF E0/E1`）= 0 个、TIFF/ARW 头（`II*\0`）= 0 个。
- **QEMU trace 归因修正（重要，也影响 Codex 旧证据的解读）**：
  - 本轮 `-trace sdcard_*_block` 在 `run.out` 里打出 183011 条 `sdcard_read_block` 和 2153 条 `sdcard_write_block`（末尾写地址如 `0x4c20000`、`0x4c40000`）。
  - 但 `sdcard_write_block` 定义在 **`hw/sd/sd.c:1184`** 的 `sd_blk_write()`，而 QEMU 的 **eMMC 也复用这个 SD 模型**（`sd.c` 的 vmstate 里就有 `emmc_extcsd_vmstate`）。本机 eMMC 是 `-drive if=sd,format=qcow2,file=.../emmc-overlay.qcow2`，SD 卡走的是机器模型单独 `blk_by_name("a6400-sd")` 的通道。
  - 结合 `card.img` 零扇区变化、`emmc-overlay.qcow2` 持续增长，这 2153 次写块**是 eMMC 写入，不是 SD 卡写入**。Codex 文档里 `run-dofname4` 拿"1919 条 `sdcard_write_block`"佐证卡被写过，同样建议复核是不是 eMMC 流量。
- **未决点（诚实保留，不做过度断言）**：串口在 72.18 s 静默、LCD 黑、按 `m` 不亮，既可能是 Codex 判定的"拍摄管线死锁"（他不挂卡也在 71.42 s 停、也测过按 MENU 无反应），也可能是"卡在曝光/管线但内核部分子系统仍活"。本轮因为误用了无效的 `h` 保活，**没能用真半按 `s` 或普通方向键做一次有效保活对照**（用户已决定不再继续为此跑模拟器）。无论未决点如何，可落地的结论是：
  1. A7R III 3.10 在当前 QEMU 模型下**无法通过按快门写出照片到虚拟卡**，问题不在卡、不在我们的模块，也不在 `ilce_7m3` 少传几个开关。
  2. 跑通的机型是仓库文档里的 **ILCE-7RM4A**（README 记 `DCIM/100MSDCF/DSC00001.JPG` 约 6 分钟墙钟落盘、12/12 成功），其依赖的模型修正（CAIF `SM_STROBE`、VFX/RC1 AIF 门控）在 A7R III 模型上没有对应实现。
  3. 若以后 Codex 还想只做"一次决定性实验"再彻底关闭这条路线，最小做法是用 **`up:100:20`（普通方向键，避免半按干扰曝光）每 20 秒墙钟保活**，同时让探针模块在客户机里每 2 秒把 `CLOCK_MONOTONIC` 和 `captureStatus` 写进 eMMC `/tmp` 文件（绕开串口静默），事后解包 `emmc-overlay.qcow2` 看客户机时间有没有越过 72 s。本轮按用户决定未执行。

### 4.5 任务 A 轮次汇总

| 轮次目录（WSL `~/emu/`） | 构建 | 条件 | 结果 |
| --- | --- | --- | --- |
| `run-v82still` | v82-offline 180500（旧基线） | 默认优先卡槽（插槽 1） | 内核 hw_id0 挂载成功，但 UI 报 Slot 1 无卡，无 DCIM |
| `run-v82p21797907245` | probe-slot2 180900 | 探针 `pm_set(197,1)`，等 65 s 墙钟 | 不弹无卡提示，OSD `2 289`；65 s 内无 DCIM |
| `run-v82p2l1797907412` | probe-slot2 | `EMU_WAIT=600` | 约 65 s 时 OSD 正常；后期黑屏，串口停在 75.06 s，无 DCIM |
| `run-v82p2s1797953735` | probe-slot2 | still-capture 选项 + campig `iif1-model` 全开，`EMU_WAIT=1500` | argv 确认开关全部生效；串口停在 71.98 s，黑屏，无 DCIM |
| `run-v82p2k1797954375` | probe-slot2 | still 选项全开 + `EMU_WAIT=1200` + `EMU_KEEPALIVE="h:150:180"`（后证实 `h` 无效） | 卡图标 `1→2`；串口停在 72.18 s；eMMC/I2C 活到 16:07；**SD `card.img` 0 扇区变化**，无 DCIM |

### 4.6 DOF 自动命名的证据边界（给 Codex 验收的明确交代）

- **未完成**："真实拍摄 → 真实写卡完成 → 每帧预期文件集合（含真实前缀）→ 异常恢复"的端到端闭环验证。原因即 §4.4，模拟器里原厂存储服务根本无法完成一次静态拍摄写卡。
- **已有、可以站得住的证据**（均为既有成果，本轮未重复冒充新跑）：
  - 前缀真实后端（`SetDcfFilePrefix` / `NotifyDcfFilePrefixToStillPool`）与模拟器菜单回读已由前序工作验证（见 `../a7r3-dof-filename-lab/acceptance/PREFIX_SET_PROBE_2026-12-20.md`、`PREFIX_TIMING_REVIEW.md`，其中 3+5 与 `_+3+4` 命名组成在模拟器菜单验证过）。
  - 命名状态机 / 菜单适配层 / `capture_gate` 互斥与超时逻辑有宿主 C11 测试覆盖（`test_capture.c` / `menu_cases.c` 等，本次 `verify_v82.ps1` 全 PASS，含 `gate.elf` ARM 裸机 `NAME_TEST_PASS`）。
  - 按任务要求，未注册任何假的 `dm_source` 来冒充真实拍摄。

---

## 5. 复现命令

### 5.1 正式离线构建 + 测试（给 Codex 验收用）

```powershell
Set-Location -LiteralPath 'C:\Antigravity document\a7r3_fw_v310'
powershell -NoProfile -ExecutionPolicy Bypass -File src/v82/scripts/verify_v82.ps1
# 手动补跑菜单表断言（不在 verify 脚本里）：
wsl -d Ubuntu -u a7r3 -- cc -std=c11 -O1 \
  -I "/mnt/c/Antigravity document/a7r3_fw_v310/src/v82/menu-ui" \
  "/mnt/c/Antigravity document/a7r3_fw_v310/src/v82/tests/test_v7_menu_data.c" \
  "/mnt/c/Antigravity document/a7r3_fw_v310/src/v82/menu-ui/v7_menu_data.c" -o /tmp/test_v7_menu_data_v82
wsl -d Ubuntu -u a7r3 -- /tmp/test_v7_menu_data_v82
```

### 5.2 任务 A 探针构建与运行（仅模拟器诊断，严禁部署探针库）

```powershell
python src/v82/scripts/build_ui_artifacts.py --fw-root unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha7_unpacked `
  --zig tools/zig/zig-x86_64-windows-0.17.1/zig.exe --out-dir build/v82-probe-slot2 `
  --define A7_LUT_MENU --define LB_RESIDENT --define LB_WATCH --define A7_DOF_SWH --define DS_ARG1=4 `
  --define DS_REPS=1u --define DS_WAIT2_TICKS=0u --define DS_S1_TICKS=1u --define A7_WIFI5G --define A7_BULB14 `
  --define A7_V82_PROBE --define A7_V82_PROBE_SLOT=1
```

```bash
# WSL 内运行最终保活轮（注意其中 EMU_KEEPALIVE 用的是无效键 h，仅用于复现 §4.4 现象）：
bash "/mnt/c/Antigravity document/a7r3_fw_v310/tmp_tools/run_v82_probe_slot2_keepalive.sh"
```

---

## 6. 最小真机测试需求（须另行授权后再做）

前置：先确认保留真机 v7.1 回滚点（`backups/v71-test1-abba41ce1a44.zip` 不要覆盖），部署 `build/v82-offline` 对应的模块包；只部署正式构建，**不要部署 `build/v82-probe-slot2`**。所有新功能默认关，逐项单独测，避免互相叠加干扰。

1. **任务 B（定时 B 门）**：M 档 + BULB，长曝降噪关、静音拍摄关。
   - 选「定时B门 → 45秒」→ 确认菜单写入选项后**不会立刻自动触发**（针对 §3.4 风险 1 重点观察）→ 半按对焦不触发（同上风险）→ 全按一次实体快门后松手 → 看是否靠注入 S2 维持并在约 45 秒自动结束、能正常回取景。
   - 重复一次在曝光中再按一次快门：验证提前结束（`cg_poll(cancel)` → `release()`）。结束后观察是否能重新布防、能否接着拍普通照片。
   - 菜单拨回「关」：验证取消布防；若发现卡在释放状态，检查是否命中 §3.4 风险 2。
   - 与「景深包围」交替运行验证互斥；对拍出的 RAW EXIF `ExposureTime` 与 45/60 秒标称值对比（看 14 位开关是否需要另行开启；定时 B 门本身不依赖第 37 项）。
2. **DOF 自动命名（真机小样本）**：在真机用原厂菜单设定一个特殊前缀（如 `_A` 或 3 字母前缀），分别开关景深包围/命名功能拍一组包围，核对每帧文件名、文件编号连续性、拍摄中断/失败恢复后下一组是否正常。
