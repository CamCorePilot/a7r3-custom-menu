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

[免责声明](#️-免责声明与使用前必读) · [下载安装](#-下载与一键安装) · [核心功能](#-核心功能) · [使用说明](#-使用说明) · [二次开发](#-二次开发与添加自定义项) · [合规致谢](#-合规许可与致谢)

</div>

---

## ⚠️ 免责声明与使用前必读

> [!CAUTION]
> **硬件风险与自担责任**：本项目涉及封闭相机系统的底层内存访问、动态库挂载与 `/usr` 分区替换。任何不当操作、固件版本不匹配、供电中断或修改失误，均可能导致相机**死机、存储卡异常、丧失官方保修甚至变砖**。请**仅在本人合法拥有的设备**上操作，所有风险由使用者自行承担。

> [!WARNING]
> **使用前必须确认的 4 条红线**：
> 1. **仅限 ILCE-7RM3（A7R III）FW `3.10`**：严禁刷入其他机型或其他固件版本。
> 2. **保留完好 `.good` 回滚备份**：刷入任何自编译版本前确认 `/usr/lib/liba7r_menu_product_v21.so.good` 可用，且始终走原子替换（`.new` → SHA1 校验 → `mv` → `remount ro`）。
> 3. **净室与版权边界**：本仓库**不包含任何 Sony 官方固件二进制、共享库（`.so`）、个人照片或专有 LUT 源文件**，仅供个人学习与技术研究。详见 [DISCLAIMER.md](DISCLAIMER.md)、[LICENSE](LICENSE) 与 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
> 4. **先仿真、后真机**：二次开发请务必先跑通离线单测与 QEMU 仿真验证，再上实体机测试。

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

## 📦 下载与一键安装

- **最新稳定版**：前往 [GitHub Releases (`v1.0.0`)](https://github.com/CamCorePilot/a7r3-custom-menu/releases/tag/v1.0.0) 下载 `liba7r_menu_product_v21.so` 与 `SHA256SUMS.txt`（附完整校验值与对应 GPL-3.0 源码 tag）。
- **首次安装前准备外部依赖**（因版权与体积未随仓库分发）：
  ```powershell
  git clone --depth 1 https://github.com/ma1co/Sony-PMCA-RE.git tools/Sony-PMCA-RE
  python -m pip install pycryptodome
  # 下载并解压 pmca-re-reloaded 的 pmca-console.exe 到 tools\pmca-reloaded\
  New-Item -ItemType Directory -Force -Path tools\pmca-reloaded | Out-Null
  Invoke-WebRequest -Uri "https://github.com/masterflai/pmca-re-reloaded/releases/download/v1.21.0/pmca-console-x86_64-windows.zip" -OutFile tools\pmca-reloaded\pmca-console.zip
  Expand-Archive -Path tools\pmca-reloaded\pmca-console.zip -DestinationPath tools\pmca-reloaded -Force
  ```
- **Windows 一键安装 / 校验脚本**（封装自 [scripts/install.ps1](scripts/install.ps1) → `tools/deploy_so.py`，自动校验依赖、`SHA-256` 并走原子替换）：

```powershell
# 1) 仅校验哈希与机内当前版本（只读安全检查）
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -SoPath .\liba7r_menu_product_v21.so -CheckOnly

# 2) 一键原子安装并自动重启（带 SHA-256 强校验与二次确认）
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 `
  -SoPath .\liba7r_menu_product_v21.so `
  -ExpectedSha256 d7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc
```

## ✨ 核心功能

- **当前真机定稿**：`liba7r_menu_product_v21.so`（`SHA1: fb49f26001e1dd6a72317653d84a3275d2f762be`，已同步 `.good` 兜底备份）
- **验证标准**：离线 Python + C11 单测全绿 → 离线 QEMU 全链路仿真 → 实体 A7R III 实拍照片 + 日志双实证

| 功能模块 | 真机状态 | 核心亮点 |
|---|---|---|
| **暗室磨砂原生菜单** | ✅ 实机通过 | 7 栏结构（快捷/拍摄/对焦/播放/连接/系统/原厂），三阶灰度卡片 + 前拨轮切页 + **长按触控自定义快捷页** |
| **7 档硬件 3D LUT** | ✅ 实机通过 | 直写 `CamCore 5×9×9`：`原厂 / 柯达Portra / 富士Provia / 星空暗红 / 富士3513 / 柯达2383 / 自定义双槽`；按 `ΔY` 智能分流守护周期，**纯色度胶片静态直出变色且零横纹** |
| **闭环直驱景深合成** | ✅ 实机 11 张全齐 | 调用原厂直驱 + `getFocusDistance()` 闭环回中心；支持双向 `2K+1` 与**仅向远端**、3 档步幅与撞墙保护 |
| **定时 B 门 + HDR 3 张** | ✅ 实机 ±0.08s | 33 档实战秒数；支持 **单张 / 连续 / 星轨间隔 / HDR 3 张（`T/4 → T → 4T`）**；第 2、3 张自动切 `MF` 锁焦防 AF-C 粘滞与跑焦，到期直发 `stopCapture(4)`，拍完自动恢复原对焦模式 |
| **焦点记忆 A/B** | ✅ 实机通过 | 一键记录当前镜头对焦刻度，随时闭环精确回位 |
| **一键场景预设** | ✅ 实机通过 | `星空模式` / `微距景深` / `扫街人文` 一键联动多项参数，底栏即时回显 |
| **QEMU 硬件仿真器补丁** | ✅ 离线全通 | 完整导出 `QEMU 11.1.3` 补丁与 35 个 CXD90014/CXD90045 外设模型（双向对焦马达、距离编码器、触控屏、前拨轮、物理快门、CamCore 预览），**零固件二进制** |

## 📸 界面预览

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

## 📖 使用说明

完整图文步骤与避坑提示请见 👉 **[docs/USER_GUIDE.md](docs/USER_GUIDE.md)**，高频操作速览：

- **自定义快捷页**：在 `快捷` 页**长按任意卡片**即可换格自定义，重启自动保存。
- **硬件 LUT**：切到 `柯达Portra / 富士Provia / 富士3513 / 柯达2383` 即可直出变色零横纹；`星空暗红` 仅在取景时护眼变红、成片自动保留星空原色。
- **景深合成**：选挡位后对好中间点按 **1 次快门**，自动步进连拍并闭环回中心（请勿在 `BULB` 档使用）。
- **定时 B 门 / HDR 3 张**：切 **`M` 档 + `BULB`**，选 `B门模式 = HDR 3张` 后按 **1 次快门**，自动完成 `T/4 → T → 4T` 并自动切回原对焦模式。
- **导入自定义 `.cube`**：
  ```bash
  python3 tools/lut/cube_to_bin.py your_film.cube --out custom.bin
  # Cineon Log 输入（如自行从本地 DaVinci Resolve 提取的 Kodak 2383）：
  python3 tools/lut/cube_to_bin.py kodak_2383_d65_rec709.cube --cineon --out custom.bin
  ```

## 🛠 二次开发与添加自定义项

完整教程与真机踩坑红线请见 👉 **[docs/DEV_GUIDE.md](docs/DEV_GUIDE.md)**，最小开发闭环只需 4 步：

1. **加菜单项**：编辑 `src/v82/menu-ui/v7_menu_data.c`（在对应分组追加 `v7_items` / 选项文本，同步 `v7_menu_data.h` 计数）；
2. **写逻辑**：在 `src/v82/menu-ui/product.c` 中参照 `fmem_item()` 按名称查索引，编写 `my_menu_set(opt)` 并在 `v7_write_opt()` 挂接（如需关菜单后台运行，并入 `DOF_ALIVE()` 宏）；
3. **离线验证**：
   ```bash
   python3 src/v82/tests/run_all_tests.py
   powershell -ExecutionPolicy Bypass -File "build\vmR3\check.ps1"
   ```
4. **仿真与部署**：先跑 QEMU 回归（`build/vmR3/run_ext_verify.py`），通过后再用原子脚本部署到自有实体机：
   ```powershell
   .\.venv\Scripts\python.exe tools\deploy_so.py build\vmR3\check\liba7r_menu_product_v21.so --direct
   ```

## 🏗 架构设计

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

## 📁 目录结构

```text
├── scripts/
│   └── install.ps1              # Windows 一键校验与原子安装脚本
├── docs/
│   ├── images/                  # README 展示截图（QEMU 原生渲染）
│   ├── USER_GUIDE.md            # 功能使用手册
│   └── DEV_GUIDE.md             # 二次开发与添加自定义项指南
├── src/
│   ├── v82/                     # 主线源码（菜单 UI、硬件 LUT、景深合成、定时 B 门、单测）
│   └── v7-bulb14/               # 历史基线参考
├── tools/
│   ├── lut/                     # .cube → A7R3 5×9×9 硬件表转换工具与单测
│   ├── svc/                     # WinUSB / Senser USB 服务模式会话驱动
│   ├── emu/                     # QEMU 仿真环境、qemu-patches/ 硬件模型补丁与 vmR3/ 全链路回归脚本
│   ├── menu/                    # 菜单节点树解析脚本
│   └── deploy_so.py             # 安全原子部署脚本
├── 3D LUT/                      # G'MIC 公开胶片 .cube（署名见 THIRD_PARTY_NOTICES.md）
├── LICENSE                      # GNU GPL-3.0 完整协议原文
├── SECURITY.md                  # 安全政策与负责任使用声明
├── DISCLAIMER.md                # 完整免责与风险声明
└── THIRD_PARTY_NOTICES.md       # 第三方开源项目与 LUT 来源清单
```

## ⚖ 合规、许可与致谢

完整归属清单与许可边界请见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)：

- **本项目主协议**：[**GNU General Public License v3.0 (GPL-3.0)**](LICENSE)（完整保留上游 `sony-a7r3-research` 目录内原有的 MIT 许可声明；他人修改并分发衍生作品时须继续以 GPL-3.0 开源）。
- **安全政策**：[SECURITY.md](SECURITY.md)
- **[`sony-a7r3-research`](https://github.com/sony-a7r3-research)**（MIT）— 原生 `View 0xFFC` 框架与渲染基线
- **`a7r3-ram-extension-menu`**（**GPL-3.0**）— `src/v82/menu-ui/bulb14.{c,h}` 所引用的 96 字节 B 门 14 位 RAW 补丁窗口数据
- **[`ma1co/Sony-PMCA-RE`](https://github.com/ma1co/Sony-PMCA-RE)**（MIT）— USB 服务模式认证与运行期依赖（需按上方步骤自行克隆）
- **[`AlphaPrism-dev/prism-research`](https://github.com/AlphaPrism-dev/prism-research)**（MIT）— QEMU 仿真脚本对接的上游环境与 PTP 容器格式参考
- **[G'MIC](https://gmic.eu)** & **[EditorHub Originals](https://editor-hub.com)**（CC0）— 仓库内公开 `.cube` 胶片色彩参考

---

<div align="center">
  <sub>如果这个项目帮你的 A7R III 焕发了第二春，欢迎点一颗 ⭐ Star！</sub>
</div>
