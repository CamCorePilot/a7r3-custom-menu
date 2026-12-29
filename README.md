<div align="center">

# a7r3-custom-menu

**给 Sony A7R III（ILCE-7RM3，FW 3.10）装上一套真正好用的暗室磨砂原生菜单**

*机内硬件 3D LUT · 闭环直驱景深合成 · 定时 B 门 HDR 3 张 · 焦点记忆 A/B · 一键场景预设*

<p>
  <img src="https://img.shields.io/badge/Camera-Sony%20A7R%20III%20(FW%203.10)-FF6A00?style=flat-square" alt="Camera" />
  <img src="https://img.shields.io/badge/Hardware-Real%20Camera%20Verified-2EA043?style=flat-square" alt="Verified" />
  <img src="https://img.shields.io/badge/Tests-Python%20%26%20C11%20PASS-0969DA?style=flat-square" alt="Tests" />
  <img src="https://img.shields.io/badge/Firmware%20Blobs-ZERO-6F42C1?style=flat-square" alt="Zero Blobs" />
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-GPL--3.0-blue.svg?style=flat-square" alt="License: GPL-3.0" /></a>
</p>

[⚠️ 免责声明](#️-免责声明必读) · [🟢 下载与安装](#-下载与安装v110) · [🔵 进阶 DIY 与二次开发](#-进阶玩家自己换-lut--加功能--二次开发)

</div>

---

📊 [真机实测、模拟器验证与技术报告](docs/results/README.md)

## ⚠️ 免责声明（必读）

> [!CAUTION]
> **所有修改相机底层系统、挂载模块、替换 `/usr` 文件的操作都属于高风险行为！** 任何操作失误、版本不匹配、中途断电或线材松动，都可能导致相机**死机、存储卡异常、丧失保修甚至变砖**。请**仅在本人合法拥有的设备**上操作，**一切后果与风险由使用者本人承担，本项目作者概不负责**。

> [!WARNING]
> **动手前先确认 3 件事：**
> 1. **只支持 Sony A7R III（ILCE-7RM3）固件 `3.10`**（在相机菜单「设置 → 版本」里看一眼，不是 `3.10` 千万别装！）。
> 2. **电池电量 ≥ 50%，准备一根能传数据的 USB 线**（别用纯充电线），尽量用电脑主板后面的 USB 口。
> 3. **本仓库不含任何 Sony 官方固件、共享库或专有 LUT 源文件**，仅供个人学习与自有设备研究使用。完整条款见 [DISCLAIMER.md](DISCLAIMER.md)、[LICENSE](LICENSE)、[SECURITY.md](SECURITY.md) 和 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

---

<table align="center">
  <tr>
    <td align="center" width="50%">
      <img src="docs/images/quick-menu.png" alt="暗室磨砂快捷页" width="100%" />
      <br /><sub><b>快捷页</b> · 三阶灰度暗室磨砂 + 长按触控自定义格子</sub>
    </td>
    <td align="center" width="50%">
      <img src="docs/images/lut-picker.png" alt="7档硬件胶片LUT" width="100%" />
      <br /><sub><b>硬件 3D LUT</b> · 7 档直写 CamCore（含自定义双槽）</sub>
    </td>
  </tr>
</table>

---

## 🟢 下载与安装（v1.1.0）

> 菜单二进制与 `v1.0.0` 真机终验版逐字节相同（`220,844 B`，`SHA-256: d7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc`）。`v1.1.0` 新增了原厂相机 USB 首次安装工具 `tools/first_install.py`。

### 第 1 步：去 Releases 下载什么？

打开 [v1.1.0 发布页](https://github.com/CamCorePilot/a7r3-custom-menu/releases/tag/v1.1.0)，下面有 4 个文件，按这张表拿就行：

| 附件名 | 要不要下 | 放哪里 / 干嘛用 |
|---|---|---|
| **`liba7r_menu_product_v21.so`** | **✅ 必下** | 菜单本体，放到项目根目录（和 `README.md` 同级） |
| **`Source code (zip)`** | **✅ 小白建议下** | 解压后就是脚本和工具目录；会用 `git clone` 的话可以不下载 |
| `SHA256SUMS.txt` | 可选 | 校验文件有没有下损坏 |
| `Source code (tar.gz)` | ❌ 不用下 | 给 Linux/开发者用的源码压缩包 |

### 第 2 步：装好 3 个前置依赖（Windows）

在解压好的项目根目录打开 PowerShell，复制执行下面几行：

```powershell
# 1) 安装 Python 依赖
python -m pip install pycryptodome

# 2) 下载 Sony-PMCA-RE
git clone https://github.com/ma1co/Sony-PMCA-RE.git tools/Sony-PMCA-RE

# 3) 下载 WinUSB 驱动绑定工具 pmca-console.exe（必须用 reloaded 版）
mkdir -Force tools/pmca-reloaded | Out-Null
Invoke-WebRequest -Uri "https://github.com/masterflai/pmca-re-reloaded/releases/download/v1.21.0/pmca-console-x86_64-windows.zip" -OutFile "tools/pmca-reloaded/pmca.zip"
Expand-Archive -Path "tools/pmca-reloaded/pmca.zip" -DestinationPath "tools/pmca-reloaded" -Force
```

> 没装 `git`？也可以手动打开 `https://github.com/ma1co/Sony-PMCA-RE` 点 **Code → Download ZIP**，解压改名为 `tools/Sony-PMCA-RE`。

### 第 3 步：按你的情况运行命令

先做一次**不连相机的离线校验**（确认 `.so` 文件放对位置且没损坏）：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install.ps1
```

然后按你的相机状态**二选一**：

- **情况 A：相机已装过引导环境，只是升级/更新菜单**
  ```powershell
  # 先检查现有环境（只读，不写入相机）
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install.ps1 -CheckOnly

  # 确认无误后升级（按提示输入 ILCE-7RM3 3.10）
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install.ps1 -Upgrade

  # 重启相机后做健康检查
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install.ps1 -Health
  ```
- **情况 B：原厂相机首次安装（需自备本地组件目录）**
  > 出于版权合规，本仓库与 Release **不包含** Sony 原厂/修改版 `libIMDB.so` 或任何专有固件库；你需要自己把 `liba7r_menu_product_v21.so` 和引导组件放进同一个本地目录（例如 `C:\bundle`）。
  ```powershell
  # 先离线核对组件目录与 SHA-256（不连相机）
  python tools/first_install.py --bundle C:\bundle --dry-run

  # 连上相机执行 USB 首次安装（自动备份 libIMDB.so.orig / profile.orig，原子替换并恢复只读）
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts/install.ps1 -FirstInstall -Bundle C:\bundle
  ```

> 详细退出码、安全边界与故障恢复说明见 [docs/INSTALL_101.md](docs/INSTALL_101.md)。

### 看不懂？直接把这段提示词复制给 AI 帮装

```text
请帮我在 Windows 上配置并安装 https://github.com/CamCorePilot/a7r3-custom-menu 的 v1.1.0。
前提声明：我知道修改相机底层有变砖风险，这是我本人合法拥有的 Sony A7R III (ILCE-7RM3, FW 3.10)，后果我自行承担。
请按顺序做：
1. 下载 v1.1.0 Release 的 liba7r_menu_product_v21.so 放到仓库根目录，校验 SHA-256 为 d7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc。
2. 安装依赖：pip install pycryptodome；克隆 ma1co/Sony-PMCA-RE 到 tools/Sony-PMCA-RE；从 masterflai/pmca-re-reloaded v1.21.0 下载 pmca-console-x86_64-windows.zip 解压到 tools/pmca-reloaded/。
3. 运行 scripts/install.ps1 做离线校验，再问我这台相机是「已有引导环境升级 (-CheckOnly / -Upgrade)」还是「原厂机首次安装 (-FirstInstall -Bundle <我的组件目录>)」，不要自己乱刷。
```

## 装完有什么功能？（界面预览）

- **当前真机定稿**：`liba7r_menu_product_v21.so`（`SHA1: fb49f26001e1dd6a72317653d84a3275d2f762be`，已实机验证并同步 `.good` 兜底备份）

| 功能 | 实测状态 | 怎么用（完整版见 [docs/USER_GUIDE.md](docs/USER_GUIDE.md)） |
|---|---|---|
| **暗室磨砂原生菜单** | ✅ 实机通过 | 7 栏页签，前拨轮切页；在 `快捷` 页**长按任意格子**可自定义替换常用功能 |
| **7 档硬件 3D LUT** | ✅ 实机试拍通过（Provia、3513 的新表只在模拟器里测过） | `原厂 / 柯达Portra / 富士Provia / 富士Velvia / 富士3513 / 柯达2383 / 自定义双槽`（**支持自行替换为任意 `.cube` LUT**）；五款都带颜色和约七成反差，取景与直出均生效，选着胶片录视频也正常。带反差的新表在最新源码里，`v1.1.0` 下载版仍是旧版 |
| **闭环直驱景深合成** | ✅ 实机 11 张全齐 | 选挡位（双向 `2K+1` 或仅向远端）后对好起点按 **1 次快门**，自动步进连拍并闭环回中心，撞限位自动早停 |
| **定时 B 门 + HDR 3 张** | ✅ 实机 ±0.08s | 切 **`M` 档 + `BULB`**，选 `单张 / 连续 / 星轨间隔 / HDR 3张（T/4 → T → 4T）`；第 2、3 张自动切 `MF` 锁焦防 AF-C 卡死，拍完自动恢复原 AF 模式 |
| **焦点记忆 A/B** | ✅ 实机通过 | 一键记住当前镜头对焦刻度，随时闭环精确回位 |
| **一键场景预设** | ✅ 实机通过 | `星空模式` / `微距景深` / `扫街人文` 一键联动多项参数，用完可继续微调 |

<table>
  <tr>
    <td align="center" width="33%">
      <img src="docs/images/scene-preset.png" alt="场景预设" width="100%" />
      <br /><sub><b>场景预设</b> · 一键切换星空/微距/扫街</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/images/focus-memory.png" alt="焦点记忆" width="100%" />
      <br /><sub><b>焦点记忆 A/B</b> · 刻度显示与闭环回位</sub>
    </td>
    <td align="center" width="33%">
      <img src="docs/images/bulb-timer.png" alt="定时B门" width="100%" />
      <br /><sub><b>定时 B 门</b> · 33 档梯度与 4 种模式</sub>
    </td>
  </tr>
</table>

<p align="center">
  <img src="docs/images/lut-swatches.png" alt="胶片LUT色卡对比" width="88%" />
  <br /><sub><b>胶片 3D LUT 色卡模拟对比</b>（左：原图 · 右：A7R3 5×9×9 硬件 LUT，颜色 + 约七成反差，按实机响应计算）</sub>
</p>

---

## 🔵 进阶玩家：自己换 LUT / 加功能 / 二次开发

### 1. 自己转 `.cube` 胶片 LUT

```bash
# 普通 Rec.709 风格 LUT（默认只转颜色；加 --luma 0.7 就连七成反差一起转，和内置胶片一样）
python3 tools/lut/cube_to_bin.py your_film.cube --out custom.bin

# Cineon Log 输入胶片 LUT（例如自行从本地 DaVinci Resolve 提取的 Kodak 2383）
python3 tools/lut/cube_to_bin.py kodak_2383_d65_rec709.cube --cineon --out custom.bin
```

> 旧版工具转出的 `custom.bin`，在相机上颜色只有原片的约三分之一，请用新版重转一次。
>
> 硬件限制：A7R III CamCore `5×9×9` 单轴偏移上限为 `±63` 格（有符号 7-bit），实测亮度每格 1 级、颜色每格约 1/3 级。特别浓的颜色改不到位，也不适合做纯黑白（高饱和物体会漏色），黑白请用原厂创意风格。

### 2. 添加自定义菜单项与二次开发

详细步骤与 6 条真机踩坑红线请见 👉 **[docs/DEV_GUIDE.md](docs/DEV_GUIDE.md)**，核心闭环：

1. 编辑 `src/v82/menu-ui/v7_menu_data.c`（追加 `v7_items` / 选项文本，同步 `v7_menu_data.h` 计数）；
2. 在 `src/v82/menu-ui/product.c` 参照 `fmem_item()` 按名查索引，编写 `my_menu_set(opt)` 并在 `v7_write_opt()` 挂接（后台运行逻辑并入 `DOF_ALIVE()`）；
3. 跑离线单测与交叉编译：
   ```bash
   # 无需任何固件文件
   python3 src/v82/tests/run_all_tests.py
   python3 tools/lut/test_cube_to_bin.py

   # 需自备本人合法拥有的 FW 3.10 解包 sysroot 与 zig 0.17.1
   powershell -ExecutionPolicy Bypass -File "build\vmR3\check.ps1"
   ```
4. **先在 QEMU 虚拟机里跑通，再上真机**：参见 [`tools/emu/qemu-patches/README.md`](tools/emu/qemu-patches/README.md) 与 `tools/emu/vmR3/run_ext_verify.py`。

### 3. 架构概览

```mermaid
flowchart LR
    subgraph Camera["Sony A7R III (im.elf 主进程)"]
        VM["ViewManager<br/>(原生视图栈)"]
        UI["View 0xFFC<br/>a7r3-custom-menu"]
        CC["CamCore 0/1<br/>5×9×9 硬件 LUT"]
        FD["直驱对焦 /<br/>快门状态机"]
    end

    subgraph Dev["本地开发与验证"]
        LUT["tools/lut/cube_to_bin.py<br/>.cube → 1620B 硬件表"]
        TEST["src/v82/tests/<br/>Python + C11 单测"]
        QEMU["tools/emu/<br/>QEMU 仿真全链路回归"]
        DEP["tools/deploy_so.py<br/>.new + SHA1 + 原子 mv"]
    end

    LUT --> UI
    TEST --> QEMU --> DEP --> UI
    UI --> VM
    UI --> CC
    UI --> FD
```

### 4. 目录结构

```text
├── scripts/
│   └── install.ps1              # Windows 离线校验、受限升级与 -FirstInstall 入口
├── docs/
│   ├── images/                  # README 展示截图（QEMU 原生渲染）
│   ├── USER_GUIDE.md            # 完整功能使用手册
│   └── DEV_GUIDE.md             # 二次开发与添加自定义项指南
├── src/
│   ├── v82/                     # 主线源码（菜单 UI、硬件 LUT、景深合成、定时 B 门、单测）
│   └── v7-bulb14/               # 历史基线参考
├── tools/
│   ├── first_install.py         # 原厂机 USB 首次安装工具（--bundle + --dry-run）
│   ├── lut/                     # .cube → A7R3 5×9×9 硬件表转换工具与单测
│   ├── svc/                     # WinUSB / Senser USB 服务模式会话驱动
│   ├── emu/                     # QEMU 仿真环境、qemu-patches/（35 个外设模型）与 vmR3/ 回归脚本
│   ├── menu/                    # 菜单节点树解析脚本
│   └── deploy_so.py             # 安全原子部署脚本
├── 3D LUT/                      # G'MIC 公开胶片 .cube（署名见 THIRD_PARTY_NOTICES.md）
├── LICENSE                      # GNU GPL-3.0 完整协议原文
├── SECURITY.md                  # 安全政策与负责任使用声明
├── DISCLAIMER.md                # 完整免责与风险声明
└── THIRD_PARTY_NOTICES.md       # 第三方开源项目与 LUT 来源清单
```

---

## ⚖ 合规、许可与致谢

本项目真诚感谢以下开源社区与研究者的工作（完整归属矩阵见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)）：

- **本项目主协议**：[**GNU General Public License v3.0 (GPL-3.0)**](LICENSE)（完整保留上游 `sony-a7r3-research` 目录内原有的 MIT 许可声明；修改并分发衍生作品须继续以 GPL-3.0 开源）。
- **安全政策**：[SECURITY.md](SECURITY.md)
- **[`sony-a7r3-research`](https://github.com/sony-a7r3-research)**（MIT）— 原生 `View 0xFFC` 框架与渲染基线
- **`a7r3-ram-extension-menu`**（**GPL-3.0**）— `src/v82/menu-ui/bulb14.{c,h}` 所引用的 96 字节 B 门 14 位 RAW 补丁窗口数据
- **[`ma1co/Sony-PMCA-RE`](https://github.com/ma1co/Sony-PMCA-RE)**（MIT）— USB 服务模式认证与运行期依赖（安装时自克隆）
- **[`masterflai/pmca-re-reloaded`](https://github.com/masterflai/pmca-re-reloaded)** — Windows WinUSB 驱动绑定工具 `pmca-console.exe`
- **[`AlphaPrism-dev/prism-research`](https://github.com/AlphaPrism-dev/prism-research)**（MIT）— QEMU 仿真脚本对接的上游环境与 PTP 容器格式参考
- **[QEMU 11.1.3](https://gitlab.com/qemu-project/qemu)**（GPL-2.0-or-later）— 硬件仿真器补丁基线
- **[G'MIC](https://gmic.eu)** & **[EditorHub Originals](https://editor-hub.com)**（CC0）— 仓库内公开 `.cube` 胶片色彩参考

---

<div align="center">
  <sub>如果这个项目帮你的 A7R III 焕发了第二春，欢迎点一颗 ⭐ Star！</sub>
</div>
