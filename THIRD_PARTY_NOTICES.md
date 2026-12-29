# 第三方来源与许可声明（Third-Party Notices）

本项目在研究、工具链与功能实现过程中引用或借鉴了以下开源项目与公开资源。在此如实列明来源、许可证及在本仓库中的使用范围。

> **许可统一说明**：本仓库整体现以 [**GNU General Public License v3.0 (GPL-3.0)**](LICENSE) 发布，与所引用的 `a7r3-ram-extension-menu`（GPL-3.0）保持完全一致；同时完整保留 `src/v82/LICENSE`、`src/v7-bulb14/LICENSE` 中上游 `sony-a7r3-research` 的原始 MIT 版权与许可声明（MIT 与 GPL-3.0 兼容）。任何人修改本项目并对外分发衍生作品时，须遵循 GPL-3.0 条款公开相应源代码。

---

## 一、开源项目与研究基线

| 项目 / 作者 | 许可证 | 本项目借鉴 / 复用内容 | 仓库位置 |
|---|---|---|---|
| [`sony-a7r3-research`](https://github.com/sony-a7r3-research) contributors (`a7r3-native-ui` 等) | MIT | 机身原生 `View 0xFFC` 框架、菜单路由、`WidgetServer` 渲染与离线测试基线 | `src/v82/`、`src/v7-bulb14/`（已完整保留原 `LICENSE` 与 `DISCLAIMER.md`） |
| [`a7r3-creative-look-lut`](https://github.com/sony-a7r3-research/a7r3-creative-look-lut) | MIT | CamCore LUT 的 405 点打包与解包 | `tools/lut/camcore_lut.py`（代码未改动，许可全文见 `src/v82/LICENSE`） |
| [`a7r3-ram-extension-menu`](https://github.com/search?q=a7r3-ram-extension-menu)（`a7r3_bulb14_data.h`） | **GPL-3.0** | B 门 14 位 RAW 的 `av-cam` 96 字节补丁窗口位置与字节定义 | `src/v82/menu-ui/bulb14.{c,h}`、`src/v7-bulb14/menu-ui/bulb14.{c,h}` |
| [`a7r3-boot-runtime`](https://github.com/sony-a7r3-research/a7r3-boot-runtime) | MIT | 生成带菜单入口的 `libIMDB.so`；启动协调器、退出桥、启动守卫 | `tools/build_imdb.py`（代码未改动）；发布包的 `bundle/` |
| [`a7r3-custom-shutter`](https://github.com/sony-a7r3-research/a7r3-custom-shutter)、[`a7r3-full-touch`](https://github.com/sony-a7r3-research/a7r3-full-touch) | MIT | 拍摄、曝光监听、存储卡刷新和触控组件 | 发布包的 `bundle/` |
| [`ma1co/Sony-PMCA-RE`](https://github.com/ma1co/Sony-PMCA-RE) | MIT | Senser USB 服务模式认证与会话协议 | 发布包的 `tools/Sony-PMCA-RE/`（代码未改动）；仓库里没有，从源码运行时自动下载 |
| [`masterflai/pmca-re-reloaded`](https://github.com/masterflai/pmca-re-reloaded) | MIT | Windows WinUSB 驱动绑定工具 `pmca-console.exe` | 发布包的 `tools/pmca-reloaded/`（v1.18.2 原文件）；仓库里没有，从源码运行时自动下载 |
| [`AlphaPrism-dev/prism-research`](https://github.com/AlphaPrism-dev/prism-research) | MIT | QEMU 仿真脚本依赖的外部环境仓库，及 PTP/IP 容器帧格式参考 | `tools/emu/`、`tools/ptp/`（上游本体目录未入库） |
| [QEMU 11.1.3](https://gitlab.com/qemu-project/qemu) | **GPL-2.0-or-later** | A7R III 硬件仿真器补丁基线与新增 CXD90014/CXD90045 模型源码 | `tools/emu/qemu-patches/`（与仓库根 GPL-3.0 兼容） |
| `alpha-fairy` | 见上游 | PTP/IP wire format 协议格式参考 | `tools/ptp/android/.../PtpIp.kt` |

---

## 二、3D LUT 胶片色彩资源

| 文件 / 内置槽位 | 来源 | 许可 / 状态 | 处理方式 |
|---|---|---|---|
| `eh-golden-hour.cube` | [EditorHub Originals](https://editor-hub.com) | **CC0**（公共领域） | 保留于仓库，可自由使用 |
| `3D LUT/kodak_portra_400.cube`（内置槽位：`柯达Portra`） | [G'MIC](https://gmic.eu) Film Emulation LUT | G'MIC / CeCILL（以官方站点说明为准） | 保留于仓库并明确署名 |
| `3D LUT/fuji_provia_400f.cube`（内置槽位：`富士Provia`） | [G'MIC](https://gmic.eu) Film Emulation LUT | G'MIC / CeCILL（以官方站点说明为准） | 保留于仓库并明确署名 |
| `3D LUT/fuji_velvia_100_generic.cube`（内置槽位：`富士Velvia`） | [G'MIC](https://gmic.eu) Film Emulation LUT | G'MIC / CeCILL（以官方站点说明为准） | 保留于仓库并明确署名 |
| `3D LUT/fuji_3513_constlclip.cube`（内置槽位：`富士3513`） | [G'MIC](https://gmic.eu) Film Emulation LUT | G'MIC / CeCILL（以官方站点说明为准） | 保留于仓库并明确署名 |
| `kodak_2383_d65_rec709.cube`（内置槽位：`柯达2383`） | **Blackmagic Design DaVinci Resolve** 内置专有胶片 LUT | **专有软件附带资源（禁止再分发）** | **已从 Git 仓库移除**；用户请自行从本地 DaVinci Resolve 获取并使用 `tools/lut/cube_to_bin.py --cineon` 转换 |

---

## 三、原厂商标与专有内容边界

1. **零官方固件二进制**：本仓库不包含任何 Sony 官方固件安装包、解包镜像、共享库（`.so`）、内核模块或个人实拍照片（`.ARW` / `.JPG`）。
2. **已移除的大体量固件元数据导出**：如原厂 `SettingNode` 节点树与多语种菜单字符串表（`tools/menu/*.json`、`ui_prototype/catalog/settings_schema.json`）已从版本控制中移除；仓库仅保留解析脚本。
3. **屏幕调试参考图**：`tools/preview/ref/quick.png` 与 `tools/preview/ref/wifi.png` 为研究者本人相机 LCD 屏幕实拍矫直图，仅用于离屏预览对齐校验，其中显示的原厂界面元素知识产权仍归 Sony Group Corporation 所有。
4. **商标说明**：`Sony`、`Alpha`、`ILCE-7RM3`、`A7R III`、`BIONZ X`、`DaVinci Resolve`、`Kodak`、`Portra`、`2383`、`Fujifilm`、`Provia`、`Velvia` 等名称及商标均归各自合法权利人所有，仅用于客观描述兼容目标与胶片色彩参考，本项目与上述权利人无任何隶属、授权或背书关系。
