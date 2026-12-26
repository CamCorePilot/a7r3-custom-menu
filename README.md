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

[⚠️ 免责声明](#️-免责声明必读) · [🟢 小白傻瓜安装](#-给小白只想直接用看这里) · [🤖 让 AI 帮你装](#-看不懂直接复制这段发给-ai-帮你装) · [🔵 进阶 DIY 与二次开发](#-进阶玩家自己换-lut--加功能--二次开发)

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

## 🟢 给小白：只想直接用，看这里

> 下面只用 **Windows 电脑**，不用会写代码，照着 3 步复制粘贴就行。

### 第 1 步：把相机连上电脑
- 相机开机，在相机里确认 **USB 连接 = 大容量存储（Mass Storage）**，插上数据线。
- 在电脑上按 `Win` 键，搜 **PowerShell** 并打开。

### 第 2 步：下载项目和必需小工具（整段复制粘贴回车）
```powershell
git clone --depth 1 https://github.com/CamCorePilot/a7r3-custom-menu.git
cd a7r3-custom-menu
git clone --depth 1 https://github.com/ma1co/Sony-PMCA-RE.git tools/Sony-PMCA-RE
python -m pip install pycryptodome
New-Item -ItemType Directory -Force -Path tools\pmca-reloaded | Out-Null
Invoke-WebRequest -Uri "https://github.com/masterflai/pmca-re-reloaded/releases/download/v1.21.0/pmca-console-x86_64-windows.zip" -OutFile tools\pmca-reloaded\pmca-console.zip
Expand-Archive -Path tools\pmca-reloaded\pmca-console.zip -DestinationPath tools\pmca-reloaded -Force
Invoke-WebRequest -Uri "https://github.com/CamCorePilot/a7r3-custom-menu/releases/download/v1.0.0/liba7r_menu_product_v21.so" -OutFile .\liba7r_menu_product_v21.so
```

### 第 3 步：一键安装（复制粘贴回车）
```powershell
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 `
  -SoPath .\liba7r_menu_product_v21.so `
  -ExpectedSha256 d7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc
```
- 按提示输入 **`yes`** 回车；
- 电脑弹窗问你要管理员权限（UAC）时点 **「是」**；
- 等 20～30 秒看到 `DEPLOYED ...` 且相机自动重启，就**装好了**！拔掉线按相机 **`MENU`** 键即可使用。

> [!TIP]
> **装完怎么导照片？** 因为安装时给相机临时绑了 `WinUSB` 驱动，以后想插线像普通 U 盘一样导照片，可以直接用读卡器，或者解除一次驱动绑定即可。

---

## 🤖 看不懂？直接复制这段发给 AI 帮你装

> 如果你用的是 Cursor / Claude Code / Codex 等带终端的 AI 工具，直接把下面整段话复制发给它，它就会一步步盯着帮你搞定。

```text
请帮我在 Windows 上把开源项目 https://github.com/CamCorePilot/a7r3-custom-menu （Release v1.0.0）安装到我的 Sony A7R III（ILCE-7RM3，固件版本必须是 3.10）上。

我完全了解并自行承担所有风险：刷写相机底层文件属于高风险操作，如因版本不符、断电或误操作导致死机、数据丢失、失保或变砖，均由我自己负责，与项目作者无关。

请你严格按以下安全要求帮我操作：
1. 先向我确认相机型号是 ILCE-7RM3 且固件版本确实是 3.10、电量 >= 50%、已插好数据线；没确认之前不要执行刷写命令。
2. 帮我按仓库 README.md 的步骤完成克隆、准备 tools/Sony-PMCA-RE、安装 pycryptodome、从 masterflai/pmca-re-reloaded v1.21.0 下载解压 pmca-console.exe 到 tools\pmca-reloaded\、下载 Release v1.0.0 的 liba7r_menu_product_v21.so。
3. 刷写前先运行 scripts\install.ps1 -CheckOnly 帮我做只读检查，并核对 SHA-256 必须是 d7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc。
4. 确认无误后再提醒我（若弹出 UAC 点「是」），执行 scripts\install.ps1 进行原子安装并等待相机重启。
5. 全程用大白话告诉我当前在干嘛、是否成功，出错立刻停下来不要硬重试。
```

---

## 装完有什么功能？（界面预览）

- **当前真机定稿**：`liba7r_menu_product_v21.so`（`SHA1: fb49f26001e1dd6a72317653d84a3275d2f762be`，已实机验证并同步 `.good` 兜底备份）

| 功能 | 实测状态 | 怎么用（完整版见 [docs/USER_GUIDE.md](docs/USER_GUIDE.md)） |
|---|---|---|
| **暗室磨砂原生菜单** | ✅ 实机通过 | 7 栏页签，前拨轮切页；在 `快捷` 页**长按任意格子**可自定义替换常用功能 |
| **7 档硬件 3D LUT** | ✅ 实机通过 | `原厂 / 柯达Portra / 富士Provia / 星空暗红 / 富士3513 / 柯达2383 / 自定义双槽`（**支持自行替换为任意 `.cube` LUT**）；4 套纯色度胶片取景与直出均生效且零横纹，`星空暗红` 仅取景护眼、成片留原色 |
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
  <br /><sub><b>胶片 3D LUT 色卡模拟对比</b>（左：原图 · 右：A7R3 5×9×9 纯色度硬件 LUT，<code>ΔY = 0</code> 零横纹）</sub>
</p>

---

## 🔵 进阶玩家：自己换 LUT / 加功能 / 二次开发

### 1. 自己转 `.cube` 胶片 LUT

```bash
# 普通 Rec.709 风格 LUT（默认纯色度转换，无横纹）
python3 tools/lut/cube_to_bin.py your_film.cube --out custom.bin

# Cineon Log 输入胶片 LUT（例如自行从本地 DaVinci Resolve 提取的 Kodak 2383）
python3 tools/lut/cube_to_bin.py kodak_2383_d65_rec709.cube --cineon --out custom.bin
```

> 硬件限制：A7R III CamCore `5×9×9` 单轴偏移上限为 `±63`（有符号 7-bit），不适合做纯黑白（高饱和物体会漏色），黑白请用原厂创意风格。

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
│   └── install.ps1              # Windows 一键校验与原子安装脚本
├── docs/
│   ├── images/                  # README 展示截图（QEMU 原生渲染）
│   ├── USER_GUIDE.md            # 完整功能使用手册
│   └── DEV_GUIDE.md             # 二次开发与添加自定义项指南
├── src/
│   ├── v82/                     # 主线源码（菜单 UI、硬件 LUT、景深合成、定时 B 门、单测）
│   └── v7-bulb14/               # 历史基线参考
├── tools/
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
