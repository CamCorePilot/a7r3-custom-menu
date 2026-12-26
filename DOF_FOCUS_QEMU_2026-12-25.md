# ILCE-7RM3 QEMU 镜头双向对焦与五张景深包围闭环报告（2026-12-25）

本报告承接 [DOF_FOCUS_QEMU_2026-12-24.md](file:///c:/Antigravity%20document/a7r3_fw_v310/DOF_FOCUS_QEMU_2026-12-24.md) 与 `tbvm70`/`tbvm71`，记录纯离线 WSL/QEMU 下彻底打通 Sony E 卡口 `0x05`/`0x06` 协议、动态距离反馈与五张景深包围全闭环的完整证据。全程未接触 USB 或真机，未修改标准 `qemu-system-arm`，未修改任何产品或探针 `.so`。

## 1. 核心根因与协议证据

通过反汇编 `av-cam.bin`（基址 `0x635c6000`）并结合只读 TCG 插件 [distwatch.c](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/distwatch.c) 动态实证，定位到全部 3 个关键契约：

1. **子字段布局表（`0x64726ef8` 与 `0x64726f7a`）**
   - `id=3`（回复 `0x05`，97 B）由位图 `id=1 r[1..8]` 解包，`fid=0x04`（10 B）位于 **`r[21..30]`**（`r[21..22]` 为对焦距离编码 LE16，`r[25..26]` 为焦距 `mm×10`），`fid=0x07`（6 B）位于 **`r[61..66]`**（`r[63]` bit0/bit3 为状态门控）。
   - `id=4`（回复 `0x06`，40 B）中 `fid=0x41`（11 B）位于 **`r[3..13]`**（`r[3..4]` 为编码器 `focus_pos`，`r[8..9]`/`r[10..11]` 为下/上限），`fid=0x42`（9 B）位于 **`r[14..22]`**（`r[14..15]` 为步进缩放系数 `scale`，`<<1` 后存 `r4+0x1c`）。
2. **距离解码公式（`0x63d008b2` → `0x6395b5ec`）**
   - 实测 5 组完全零误差吻合 $\text{distance\_mm} = \lfloor 1000 \times 2^{(\text{code} - \text{0x180}) / 64} \rfloor$：
     - `tbvm70`（`0x0000`）→ `15`（`0x000f`，理论 `15.625`）
     - `tbvm72`/`tbvm75`（`t=4.321s` 首帧 `0x0100`）→ `250`（`0x00fa`，理论 `250.0`）
     - `tbvm79`/`tbvm81`（`0x0120`）→ `353`（`0x0161`，理论 `353.5`）
     - `tbvm74`（`0x0180`）→ `1000`（`0x03e8`，理论 `1000.0`）
     - `tbvm76`（`0x0240`）→ `8000`（`0x1f40`，理论 `8000.0`）
   - 方向契约：`code` 增大代表距离变**远**；`product.c` 中 `dir=0`（近端，`0x1D +14`）使 `focus_pos` 增大，故 `code = base + (6000 - focus_pos) / div`。
3. **帧号错位根因（`0x63858064` 与 `cxd90045_lens.c:723`）**
   - 原 `cxd90045_lens.c` 第 723 行对 `id=4`（`0x06`）回包强制执行 `opcode+1`，而 `id=3`（`0x05`）回原 `opcode`。
   - `tbvm78` 实证：除第 0 帧外，`0x63858064`（`cmp r0, sb`）永远 `r0 = r9 - 1`（`0x64` vs `0x65`、`0x65` vs `0x66`……），导致 `0x6385806a` 每帧都跳过 `id=5` 解析，距离永远锁死在首帧快照。
   - `tbvm80`（`VM_SYNC_SEQ=1`，同回 `opcode`）实证 `n=0/1`（`0x5e`/`0x5f`）通过，但 `n>=2` 起因 `0x05` 晚 1 帧进入仍恒差 `1`（`0x5f` vs `0x60`）。
   - `VM_SYNC_SEQ=3`（`id=3` 回 `opcode+1`，`id=4` 回 `opcode`）对齐 `n>=2` 后，`0x05` 距离每 33 ms 实时刷新。

## 2. 独立实验改动与哈希

改动均限定于独立实验构建脚本与只读工具，未改 `src/`、未改 `cxd90045_lens.c`、未改标准 `qemu-system-arm`：

- [modelMotor.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/modelMotor.py)：在独立 `qemu-vmmotor` 中新增环境变量门控 `VM_LIMIT`、`VM_DIST_SCAN`、`VM_DIST`/`VM_DIST_BASE`/`VM_DIST_DIV`、`VM_DIST_F07`、`VM_SYNC_SEQ`。
- [run_focus_test.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/run_focus_test.py)、[run_dist_scan.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/run_dist_scan.py)、[bootWatch.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/bootWatch.py)、[distwatch.c](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/distwatch.c)：只读观测与自动停机脚本。

| 文件 | SHA256 |
|---|---|
| 标准 `qemu-system-arm`（未改动） | `d8e00ad18422a8b4fa7840f94eed168d13b51839260b5921787c724de95e902c` |
| 实验 `qemu-vmmotor` | `f110312349beaf2fdeffe5b93254553c5c2e8102267f960cbfb12788b830e59d` |
| 复用诊断库 `build/vmR3/out/liba7r_menu_product_v21.so`（未改动） | `3190e6479e52bbb564c2a8bf3b25b531a92e828a7ef96806d8a42d85df90cf01` |

## 3. 实验轮次汇总

| 轮次 | 关键环境变量 | `vmdist` 实测 | 关键结论 |
|---|---|---|---|
| `tbvm70` | `VM_ENCODER=1`（历史基线） | 恒 `0x000f`（`15`） | 原生双向 `0x1D` `±1`，`dswall` 停于 1 张 `DSC00001.JPG` |
| `tbvm71` | `VM_ENCODER=1`, `VM_SCALE=4`（历史基线） | 恒 `0x000f`（`15`） | 原生双向 `0x1D` `±14`，`dswall` 停于 1 张 `DSC00001.JPG` |
| `tbvm72`–`73` | `VM_DIST_SCAN=1`, `VM_LIMIT=1`, `VM_DIST_F07=8` | 恒 `0x00fa`（`250`） | 首次摆脱 `15`；确认仅快照初始化帧 |
| `tbvm74` | `VM_DIST=1`, `BASE=384(0x180)`, `DIV=1`, `F07=8` | 恒 `0x03e8`（`1000`） | 验证 `0x180→1000`；电机走完仍不刷新 |
| `tbvm75` | `VM_DIST_SCAN=1`, `F07=8` + 按键触发 | 恒 `0x00fa`（`250`） | 确认即使 `code` 扫遍 `0x0080..0x0600` 仍锁死首帧 |
| `tbvm76` | `VM_DIST=1`, `BASE=576(0x240)`, `DIV=1`, `F07=9` | 恒 `0x1f40`（`8000`） | 验证 `0x240→8000`，排除仅因 `r[63] bit0` 挡住 |
| `tbvm77`–`78` | 挂载只读 `distwatch.so` | `0x00fa`（`250`） | 实证 `0x63858064` 从第 1 帧起恒 `r0 = r9 - 1` |
| `tbvm79`–`80` | `VM_SYNC_SEQ=1`（+ `distwatch.so`） | `0x0161`（`353`）/`0x00fa` | 验证 `0x120→353`；`n=0/1` 对齐，`n>=2` 仍晚 1 帧 |
| **`tbvm81`** | **`VM_SYNC_SEQ=3`, `VM_DIST=1`, `BASE=288`, `DIV=1`, `VM_LIMIT=1`, `F07=9`, `SCALE=4`** | **`353 → 303 → 261 → 303 → 353 → 411 → 478 → 411 → 353 mm`** | **五张双向景深包围全闭环通过，零 `dswall`/零 `dswrty`** |

## 4. `tbvm81` 验收证据

- **VM 与进程状态**：运行完毕自动停机，`pgrep -af qemu` 为空。
- **原生双向 `0x1D` 总线指令**（共 8 条，零空帧，均在 `moving=0` 触发曝光）：
  `30322:+14`、`32224:+14`、`34026:-14`、`34626:-14`、`35294:-14`、`36896:-14`、`38498:+14`、`39032:+14`（控制字均为 `00 2c`）。
- **曝光与电机位置（`CAPTURE_REQ`）**：
  - 第 1 张（中心）：`29915 ms`，`pos=6000`（`0x161` = `353 mm`）
  - 第 2 张（近 1）：`31065 ms`，`pos=6014`（`0x12f` = `303 mm`）
  - 第 3 张（近 2）：`32862 ms`，`pos=6028`（`0x105` = `261 mm`）
  - 第一次回中（`dsret 1`）：`pos=6028 → 6014 → 6000`（`0x161`，残差 **`0`**，2 步）
  - 第 4 张（远 1）：`35864 ms`，`pos=5986`（`0x19b` = `411 mm`）
  - 第 5 张（远 2）：`37415 ms`，`pos=5972`（`0x1de` = `478 mm`）
  - 第二次回中（`dsret 3`）：`pos=5972 → 5986 → 6000`（`0x161`，残差 **`0`**，2 步）
  - 结束事件：`dsend 0 0 5`；`S2` 边沿 `10` 条（5 按下 / 5 抬起）。
  - 断言：`[6000, 6014, 6028, 5986, 5972]` 满足严格有序（`x2 > x1 > x0 > x3 > x4`）、5 位置互异、双向跨越中心、两次回中残差均为 `0`。
- **虚拟卡落盘文件**（全部经 `PIL.Image.load()` 完整解码，`5168×3448`，`688,128 B`，快门 `0.004s`）：
  - `DSC00001.JPG`（`06:05:19`，文件 SHA256 前 12 位 `005fab653edc`）
  - `DSC00002.JPG`（`06:05:20`，`6281d70a4e0c`）
  - `DSC00003.JPG`（`06:05:22`，`69cecf655ab9`）
  - `DSC00004.JPG`（`06:05:25`，`ea9c65e163ea`）
  - `DSC00005.JPG`（`06:05:27`，`647a108085ed`）
  - 说明：5 张像素哈希均为 `c3d0f8bac8cb`，因仿真画面为静态彩条 `liveview-source=bars`。

## 5. 边界与后续事项

- `p10part.img` 中未生成 `::/a7r_trace.txt`（原因未深究），本报告事件流均直接取自 `serial.log` 与 `run.out` 去重后的原始记录。
- `VM_SYNC_SEQ=3` 通过在 `qemu-vmmotor` 中让 `id=3`（`0x05`）回 `opcode+1` 补偿了 `tbvm80` 观测到的 `n>=2` 帧错位；详见第 6.1 节对 `0x6384ab28`/`0x6384ab5c` 的静态核查结论。
- 本次纯离线仿真仅验证固件控制、总线双向步进、距离反馈、两次回中及写卡闭环，不包含真实镜头光学合焦、齿隙/失步特性或真机部署实拍验收。

## 6. 补充收口验证（`tbvm83`–`tbvm91`）

### 6.1 `0x6384ab28` / `0x6384ab5c` 帧号写入时机核查
- `0x638895b6`（`0x63d05880` → `0x6384aaf4`）：收到 `id=5`（`0x05`）写 `r2+0x14`，仅当 `r2[6] == r3+0xc` 时写 `r3+0x10`。
- `0x638895e4`（`0x63d05884` → `0x6384ab28`）：收到 `id=6`（`0x06`）写 `r2+0x18`，仅当 `r2[6] == r3+0xc` 时写 `r3+0x14`。
- `0x6384ab5c`（经 `0x63d05906`/`0x63d0590a` 被 `0x6388991c` 与 `0x63889930` 调用）：新周期到来时滚动备份 `r3+0xc → r3+0`，写入新 `r3+0xc`，并清 `r3+0x10 = r3+0x14 = 0xff`。
- 结论：已确认 `cxd90045_lens.c:723` 中 `pay[0]==4 ? opcode+1 : opcode` 写反是恒差 1 帧的根因；暂未改动标准 `qemu-system-arm`，继续在独立 `qemu-vmmotor` 中通过 `VM_SYNC_SEQ=3` 隔离验证。

### 6.2 多镜头与近端硬限位边界（`tbvm83` / `tbvm84`）
- [modelMotor.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/modelMotor.py) 已将中心点由硬编码 `6000` 改为 `s->spec->focus_max_steps / 2`（与 `cxd90045_lens.c:1047` 一致），并新增 `VM_DIST_MIN_CODE`/`VM_DIST_MAX_CODE` 距离硬限位；重编独立 `qemu-vmmotor`。
- **`tbvm83`（`selp1650`, `scale=2`, `base=256`, `min-code=256`）**：近端 `250 mm`（`0xfa`）撞墙退让原生复现——`8192 (0xfa)` → `+7` 撞墙（`dswall 0 0xfa 2`）→ 回中 `8192` → 远向死区重试 1 次（`dswrty 2 0xfa 1`）→ `8185 (0x10d)` → `8178 (0x122)` → 回中 `8192 (0xfa, 残差 0)` → `dsend 0 0 5`。3 张 `DSC00001..03.JPG` 均经 `PIL.Image.load()` 解码为 `5168×3448` RGB JPEG（`688,128 B`，快门 `0.004s`，SHA256 互异：`f75a7d677d6a`、`2c94d5b1fe45`、`36856f5d69c7`）。
- **`tbvm84`（`sel2470gm`, `scale=6`, `base=288`）**：步幅按缩放系数精准线性放大至 `±21`（对照 `scale=2→±7`、`scale=4→±14`、`scale=6→±21`）；5 次 `CAPTURE_REQ` 全 `moving=0`（`16384→16405→16426→16363→16342`），零 `dswall`/零 `dswrty`，两次回中残差均为 `0`（`0x161`），`dsend 0 0 5`。5 张 `DSC00001..05.JPG` 均经 `PIL.Image.load()` 解码为 `5168×3448` RGB JPEG（`688,128 B`，快门 `0.004s`，SHA256 互异：`dec977424688`..`498ea4abbb4e`）。

### 6.3 无探针最新正式包真实 UI 按键回归（`tbvm85`–`tbvm91`）
- **重要发现**：历史目录 [build/v82-final/liba7r_menu_product_v21.so](file:///c:/Antigravity%20document/a7r3_fw_v310/build/v82-final/liba7r_menu_product_v21.so)（`Dec 23 05:08`，`212,724 B`，SHA256 `3a19ceae...`）**早于** [product.c](file:///c:/Antigravity%20document/a7r3_fw_v310/src/v82/menu-ui/product.c)（`Dec 24 15:34`）的 `ds_edge` 双边沿首帧触发修复（不含 `dsidle`/`dscap`），`tbvm85` 验证其未触发景深。后续验证改用同源最新**无探针**正式包 [build/vmR3/check/liba7r_menu_product_v21.so](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/check/liba7r_menu_product_v21.so)（`Dec 24 15:35`，`212,868 B`，含 `dsidle`/`dscap`，不含 `vms2`/`vmdist`，[tests.log](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/check/tests.log) 全绿）；未覆盖历史 `build/v82-final/`。
- **QEMU 拨轮通道实测（`tbvm87`）**：在 `ilce_7m3` 板上 TPU `ch=0` 为控制转盘（`0x150701da`），`ch=1` 为后拨轮（`0x1507003a/3b`），`ch=2` 触发 `0x15070230` 并关闭菜单而非前拨轮（`0x1507004a/4b`）。因此后续通过产品自带持久化配置 `/tmp/a7r_quick.bin`（`QK01` 自定义快捷页，见 [run_prod_suite.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/run_prod_suite.py) 与 [run_prod_bulb.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/run_prod_bulb.py)）进行无改动 UI 导航，同时实证 `QK01` 加载（`qld 1 0x2c`）与菜单自动关闭边界（`tbvm88` 停留至 ~`28.5s` 自动关菜单）。
- **无探针景深合成负例/正例**：
  - `tbvm86`（默认空卡槽 1，`1 ----`）：真实按键 `m→up→left→ret→down→ret` 命中 `dsgo → dsidle → dscap → dsctr 0x161 → dssh 1..4 → dsend`，因无卡 `0` 次 `CAPTURE_REQ` 且 `36.980` 远 2 出现 `dswall`。
  - **`tbvm89`（真实按键切 `优先卡槽→插槽2` 后跑 5 张景深包围）**：`pmw/pmv 0xbb=1`（`[2] 629`），8 条原生双向 `0x1D`（`+14,+14,-14,-14,-14,-14,+14,+14`），5 次 `CAPTURE_REQ` 全 `moving=0`（`6000→6014→6028→5986→5972`），零 `dswall`/零 `dswrty`，两次回中残差均为 `0`（`0x161`），`dsend 0 0 5`；5 张 `DSC00001..05.JPG` 均经 `PIL` 解码为 `5168×3448` RGB JPEG（`688,128 B`，快门 `0.004s`，SHA256 互异：`e5b0948a6397`、`de5bd0666b3b`、`6e70e09e224a`、`4cbc84d59fe3`、`f179807073b7`）。后半段因默认 `pm(144)=1` 下 `ch=1` 调光圈而非快门（快门仍为 `1/250`），`tbe 1 2 45` 正确拒绝非 `BULB` 待命。
- **无探针定时 B 门（`tbvm90` / `tbvm91`）**：
  - 经菜单项 `转盘设置`（`proc 144→0`）后 `ch=1` 拨至 `M / BULB`，选 `定时B门→45秒`：`tbds` 实读 `0xffff`、`tbm 1 2 45` 待命。
  - `tbvm90`：曝光 `7.750 s` 后二次按 `spc:150` 触发 `tbcancel` 与 `tbrr 0 0`（无错误），因仅等 `55s` 墙钟未完成写卡。
  - **`tbvm91`**：`tbpr 0 3`（`0x8f95`）→ `tbrr 0 0`（`0x9766`，`2.001 s`）→ `tbcancel`，零 `tbrelto`/`tbstop`/`tberr`/`tbdis`/`tbbusy`；落卡唯一 1 张 `DSC00001.JPG` 经 `PIL` 解码为 **`7952×5304` RGB JPEG（`1,212,416 B`，EXIF `ExposureTime=2.0 s`，`dt=2017:01:01 06:05:31`，SHA256 `e13b148ac62e`，像素哈希 `648fac566e32`）**，无误拍普通照。

### 6.4 收尾哈希与进程状态（`pgrep -af qemu` 为空）

| 文件 | SHA256 |
|---|---|
| 标准 `qemu-system-arm`（未改动） | `d8e00ad18422a8b4fa7840f94eed168d13b51839260b5921787c724de95e902c` |
| 实验 `qemu-vmmotor`（最新，含通配中心与硬限位） | `fd90af2e6860a311fd9e79a19d8c84959b947ff065c45fb6ac12ad7873cbd7ed` |
| 历史 `build/v82-final/liba7r_menu_product_v21.so`（未改动，旧版无 `dsidle`/`dscap`） | `3a19ceaef74d4d1b48e11dca9e7ff2c9fd30b231488016d3b4f99ea98eb5a0ba` |
| 最新无探针 `build/vmR3/check/liba7r_menu_product_v21.so` | `47365c2622a02e0a52236975667bd87cd2ff448de92886e79bb9a8aa4eca3e1e` |
| 诊断库 `build/vmR3/out/liba7r_menu_product_v21.so`（未改动） | `3190e6479e52bbb564c2a8bf3b25b531a92e828a7ef96806d8a42d85df90cf01` |

## 7. 第 1 档全量补测与第 2 档可行性摸底（`tbvm92`–`tbvm99`）

均使用现有 `qemu-vmmotor`（`fd90af2e...`）与最新无探针正式包 `build/vmR3/check/liba7r_menu_product_v21.so`（`47365c26...`），运行脚本见 [run_tier1.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/run_tier1.py)；未改动 `src/` 或标准 `qemu-system-arm`。

### 7.1 定时 B 门剩余边界与 EXIF 倍率归因
- **EXIF 倍率差异根因**：`qemu-vmmotor` 链接的 `vmclockstable.c` 已将 CXD90045 `ch12`（预分频 `7`）修正为 `31000 Hz`（对应 `av-cam 0x638f9674` ticks/31），因此 `tbvm91` 精确得到 `2.001 s → et=2.0`；历史 `tbvm03/05` 使用的是未修时钟的 `qemu-vmr3b`，才出现 `15–16×` 倍率。此外 `vmr3stable.o` 已内建模式盘 ADC 切档（`fixed-level=356` 默认 `M` 档）。
- **`tbvm92`（`--case tb-edge`，全绿）**：
  - 互斥：`tbm 9 2 1`（自定义 `1s`）待命中触发 `景深合成`，返回 `dbbulb 0xffff 0xff00 1` 且保持待命。
  - 到点自动释放：`tbpr 0 3`（`0x9b90`）→ `tbrr 0 0`（`0x9f9c`，**`1.036 s`** 自动释放，无 `tbcancel`/`tbrelto`/`tbstop`），落卡唯一 1 张 `DSC00001.JPG`（`7952×5304`，`1,212,416 B`，`PIL` 全解码，SHA256 `4821033988a3`；注：EXIF `ExposureTime=1/10 s`，同 `tbvm97`/`tbvm99` 短时长 `0.85–1.04 s` 一致，疑似仿真短曝起步量化/扣减，待真机对照）。
  - 切档解除：重新待命后 `sendkey 3`（`VM DIAL 9`）立即触发 `tbdis 0xbd8`，无误拍。
- **`tbvm98`（`--case tb-timeout`，全绿）**：`T 29.438 tbm 9 2 1` 待命，周期轻开关菜单保活，至 `T 149.526` 触发 **`tbdis 0x1d518`**（`120,088 ms`，仍为有效 `BULB 0xffff`），自动解除且无误拍。
  （`tbvm95`/`tbvm96` 为脚本等待 `pmv` 过早关菜单导致超时，已改为等 `pmw`。）

### 7.2 景深命名整机测试（`tbvm93`）——命中正式包真隐患
- **前缀改名实证生效**：`dninit 0 0x24 0` → `dnmode 1 1` → `dnmax 0 1` → `dnhit 1 0 1`，卡上落盘 **`DOF00001.JPG`**（`7952×5304`，`1,212,416 B`，`et=0.004 s`，`PIL` 全解码，SHA256 `0723ead5954b`）。
- **发现真 bug（待确认后修复）**：`T 35.491 dsend 0 0 5` 后等待 `80 s`，`/tmp/a7r_trace.txt` 停在 `16,001 B` 再无推进、**未触发 `dnclr`**——确认 [product.c](file:///c:/Antigravity%20document/a7r3_fw_v310/src/v82/menu-ui/product.c) 第 `1699–1703` 行在同时启用 `A7_TIMED_BULB` 与 `A7_DOF_CAMNAME` 时，`DOF_ALIVE()` 为 `(ds_phase!=0||gate.state!=CG_IDLE)`，**漏掉了 `|| dof_menu_txn()!=0`**。若尾帧落卡晚于 `dsend`，定时器将停转、前缀不会自动恢复为 `DSC`。
- 另本轮 `tbvm93` 偶发未完成镜头握手（`dsctr=0`、`focuslog` 为空、`dswall` 停在 `1` 张）。

### 7.3 长曝 14 位 RAW 单变量对照（`tbvm97` vs `tbvm99`，全绿）
同为 `RAW`、`未压缩`、`长曝光降噪=关`、`自定义 1s` B 门，双双成功落卡 `85,328,896 B` 未压缩 `.ARW`（彻底排除 `tbvm06` 当时因 `LDNR=开` + `5s` 未写完导致的“无法出 RAW”疑虑）：

| 轮次 | `长曝14位RAW` | `b14s` | 文件 SHA256 | `BitsPerSample` | `WhiteLevel` | EXIF `ExposureTime` | 20 万像素采样 |
|---|---|---|---|---|---|---|---|
| `tbvm97` | 关 | 默认 `b14b=0` | `6ceec6902ab6` | **`12`** | **`16380`** | `1/10` | `{1024, 14800}`（`mod4==0`） |
| `tbvm99` | 开 | **`b14s 1 0 1`** | `55751b0b060a` | **`14`** | **`16383`** | `1/10` | `{1024, 14800}`（静态彩条） |

说明：元数据位深管线 `12/16380 → 14/16383` 已离线实证；因传感器输出为合成静态彩条，低 2 位真实噪声细节须待真机验证。

### 7.4 小尾巴核查与第 2 档可行性结论
- `::/a7r_trace.txt` 缺失归因：[product.c](file:///c:/Antigravity%20document/a7r3_fw_v310/src/v82/menu-ui/product.c) 写入 guest `/tmp/a7r_trace.txt`（即 `emmc-overlay.qcow2` 内的 `p10`），此前检查的是静态只读 `inputs-*/p10part.img`。
- `tbvm86` 无卡槽远 2 `dswall`：同轮 `WIRE` 记录截止 `36829 ms`，而带卡的 `tbvm89` 正常走完 5 张无 `dswall`（仍视为无卡边角现象，未再深究）。
- 第 2 档源码摸底：`touchscreen=on`（`cxd90045_touch.c` 已接 `QemuInputHandler` 绑 `vph`，**高可行**）；`LUT`（`cxd90045_cam.c` 有 `cxd90045_campig_lut_words()`，可测 405 字读回但不见画质，**中**）；`自定义快门音`（已开 `audio-io=on`，可测事务但听不见音质，**中**）；`bcm4339=on`（已接 SDIO/BT UART3，仅控制面无射频吞吐，**中低**）；上游标准 QEMU `cxd90045_lens.c:723`（1 行补丁但须回归 `a6400`/`a7c`，**高**）。
- 进程检查：`pgrep -af qemu` 为空。

## 8. `DOF_ALIVE()` 修复与 `tbvm101` 景深命名全闭环验收

- **产品代码最小修复**：[product.c](file:///c:/Antigravity%20document/a7r3_fw_v310/src/v82/menu-ui/product.c) 第 `1700–1705` 行在同时启用 `A7_TIMED_BULB` 与 `A7_DOF_CAMNAME` 时，将 `DOF_ALIVE()` 补齐为 `(ds_phase!=0||gate.state!=CG_IDLE||dof_menu_txn()!=0)`（经排查全文件无第二处同类宏遮蔽）。注：正常路径下 `dof_menu_flow_stop()` 会在 `dsend` 时恢复前缀并清零 `dm.txn`（故无 `dnclr` 属正常设计），本次修复保证中止/异常尾帧延迟到达（`dm.txn!=0`、`gate.state==CG_IDLE`）时定时器继续保活直至完成 `dnclr`。
- **重新构建与离线测试**：`build/vmR3/check.ps1` 全绿（Python 3 项 + C11 10 组 + ARM 门控断言 `NAME_TEST_PASS`），生成最新无探针正式包 [build/vmR3/check/liba7r_menu_product_v21.so](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/check/liba7r_menu_product_v21.so)（`212,900 B`，SHA256 **`e256f25eafb7f3b48c0c60f50a872cea13f83ff16e9fd28fa1929be6b861fd01`**；含 `dsidle`/`dscap`/`tbm`/`tbpr`/`tbrr`/`dninit`/`dnhit`/`b14s`，不含 `vms2`/`vmdist`）。历史 `build/v82-final/` 与标准 `qemu-system-arm` 均保持未改动。
- **`tbvm100` 归因**：[run_tier1.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/run_tier1.py) 此前漏设 `RM3_HS="1"` 导致 `tbvm93`/`tbvm100` 未完成镜头握手（`dsctr=0`、`F--`），但同时验证了 `dnhit 1` 在等待 `20.8 s` 后成功扫中延迟落卡的 `DOF00001.JPG`。
- **`tbvm101`（补齐 `RM3_HS="1"`，新无探针包 `e256f25e...`，全绿）**：
  - `dninit 0 → dnmode 1 → dnmax 0 1 → dsgo 5 2 0x401 → dsctr 0x161`；
  - 5 次 `CAPTURE_REQ` 全 `moving=0`：`6000 → 6014 → 6028 → 5986 → 5972`；两次回中 `dsret 1`/`dsret 3` 均为 `0x161`（残差 **`0`**）；`dnhit 1..5` 全部命中；`dsend 0 0 5`；
  - `dsend` 后再按 1 次普通快门，实证文件名前缀自动恢复为 **`DSC`**：
    - `DOF00001.JPG`（`5168×3448`，`688,128 B`，`et=0.004 s`，`0e3798802021`）
    - `DOF00002.JPG`（`5168×3448`，`688,128 B`，`et=0.004 s`，`ba8481d8ca17`）
    - `DOF00003.JPG`（`5168×3448`，`688,128 B`，`et=0.004 s`，`3292ddfb91e5`）
    - `DOF00004.JPG`（`5168×3448`，`688,128 B`，`et=0.004 s`，`bc1dfb04683e`）
    - `DOF00005.JPG`（`5168×3448`，`688,128 B`，`et=0.004 s`，`091fd1f0d60f`）
    - `DSC00006.JPG`（`7952×5304`，`1,212,416 B`，`et=0.004 s`，`e126473afc63`）
  - 全部 6 张经 `PIL.Image.load()` 完整解码；`pgrep -af qemu` 为空。
