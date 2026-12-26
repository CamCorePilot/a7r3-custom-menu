# Sony A7R III (ILCE-7RM3) FW 3.10 深度魔改项目移交说明书（For Claude）

> **编写时间**：2026-12-07（UTC）  
> **交接目的**：将已完成的前期固件解包、实机升级校验、服务模式配置备份、交叉编译链搭建与菜单交互原型，零信息损耗地移交给 Claude 继续开发与实机推进。  
> **核心铁律**：严守“离线仿真/单测 → 纯 RAM 实机验证（拔电池复原）→ 全部稳定后才考虑持久化底座”，绝不拿主力机盲刷未验证文件。

---

## 一、目标硬件与实机验证基线

以下参数均已通过只读 USB 通信在当前连接的真机上实测核对（非猜测）：

| 项目 | 实测确认值 |
| --- | --- |
| **机型（Model）** | `ILCE-7RM3`（原版 Sony A7R III，**非**换屏版 `ILCE-7RM3A`） |
| **产品代码（Product code）** | `0032829325` |
| **序列号（Serial number）** | `05089816` |
| **地区代码（Region）** | `CX62001_CN2`（国行大陆区） |
| **当前机身固件版本** | **`3.10`**（接手前已由用户从原厂 `3.00` 官方升级至 `3.10`，并通过只读 `info` 二次校验） |
| **当前挂载镜头** | `Model 0xa0c57e`（Type `0x0`, Region `0x0`, 镜头固件 `1.02`） |
| **USB 枚举 ID** | 大容量存储：`USB\VID_054C&PID_0BFF`（`Service: USBSTOR`）<br>MTP：`USB\VID_054C&PID_0BFE`（官方升级需用 Mass Storage） |
| **SoC / 系统架构** | 三核异构：`CXD90045` BIONZ X<br>• ARMv7 Cortex-A Linux `3.0.27` + `glibc 2.11.2`（单进程 `/usr/bin/im.elf`）<br>• ARM/Thumb RTOS `av-cam.bin`<br>• MIPS32 小端视频协处理器 `vcd_firmware.bin` |

### 用户最终需求（“所有能实现的功能全都要 + 换电池持久化 + 全新原创菜单”）
1. **全新原创现代美观菜单（`640×480`）**：不照抄索尼旧菜单或 A7M4 新菜单，做成**现代卡片式仪表盘**，高对比暗底、触控 + 五维键/波轮双操作，同时保留**跳转原厂子界面**和**切回原厂旧菜单**的兜底入口；
2. **全界面触控 + 回放双指捏合缩放**：解锁主菜单、`Fn` 快捷面板、参数滑条触控，以及回放 JPEG / `.ARW`（`m_contType ∈ {5, 15}`）双指缩放；
3. **自定义拍照取景 HUD**：电影宽画幅遮幅线（`2.39:1` / `65:24` / `1:1`）、星空暗红护眼滤镜、解除录影/强光屏幕自动降亮；
4. **BCM4339 5GHz Wi-Fi 无线提速**：解锁 `802.11ac` 5GHz 热点（优先非 DFS 信道 149 / 36）提升传图速度；
5. **SD 卡自定义电子快门音**：`16 ms` 低延迟同步触发 + 连拍抢占；
6. **拍摄与画质策略扩展**：机内自动景深合成（Focus Bracketing）+ 长曝光/B 门强制保留 14-bit RAW；
7. **BIONZ X CamCore 硬件 3D LUT**：`5×9×9`（405 点 8-Bank `1,620 B`）硬件直出/监看色彩风格（**必须**带关机自动复位防污染 `Backup.bin`）；
8. **最终持久化（换电池/断电不掉）**：全部功能在纯 RAM 模式跑稳后，统一接入 `a7r3-boot-runtime`（`libIMDB.so` 扩展 + `60s` 双槽 `boot-guard` + SD 卡根目录 `DISABLE_MODS` 应急跳过文件）。

### 已向用户明确“硬件焊死做不到”的边界（勿再浪费时间折腾）
- 4K 60fps 视频、10-bit 4:2:2 内录/外录 RAW（IMX251 带宽与硬件编码 IP 物理限制，实验日记已证伪 4K60 路径）；
- 突破 10 fps 连拍或物理扩大连拍缓存；
- 提升原生高感画质或改写 RTOS 相位对焦追踪算法；
- 将卡槽 2 物理升级为 UHS-II 或突破 USB 总线极限；
- 重新打包加密签名官方 `.dat` / `.exe` 固件刷机（`FDAT` 末尾 256 字节为索尼 RSA-2048 签名，无私钥不可伪造）。

---

## 二、已完成进度清单（Claude 接手后无需重做）

1. **官方 `v3.10` 固件已完整提取与解包**
   - 原始安装包：`%USERPROFILE%\Downloads\Update_ILCE7RM3V310.exe`（`313,011,160 B`，SHA-256 `03C9152C08E8C4BEA2B2C572DDF63BEA10AE5E9755879A373A063C899A706B54`，Authenticode `Valid`）**保持只读未改**。
   - 已从偏移 `0xae9d4` 提取 `303,614,376 B` 到 `extracted_pkg\FirmwareData_ILCE7RM3V310.dat`（头 8 字节为 `\x89UFU\r\n\x1a\n`）。
   - 已使用 `tools\fwtool\fwtool.py`（`CXD90045` 密钥）解密并完整展开到 `unpacked\`（含 `nflasha15_unpacked`、 `nflasha7_unpacked`、`nflasha3_unpacked`、`initrd.img_unpacked`、`updater.img_unpacked`；注意 `nflasha5` 为 `WBI1` 休眠镜像未展开）。

2. **服务模式已自动打通 + 全部密钥已导入**
   - 已下载并校验 `masterflai/pmca-re-reloaded` `v1.18.2`：`tools\pmca-reloaded\pmca-console.exe`（ZIP SHA-256 `587E5BC33109F206A809C727DF5A061E6E2753037889163D6F6E9CC219BEA94C` 校验一致）。
   - 已从本地克隆的 `Sony-PMCA-RE` 与 `fwtool` 导入全部 4 类密钥：`服务模式密钥`、`XPD 校验和密钥`、`SPK 密钥材料`、`FDAT 密钥材料`，执行 `pmca-console.exe keys status` 全部显示 **`已具备`**。
   - 实测 `pmca-console.exe` 在本机可自动分配/卸载临时 WinUSB 驱动，**无需手动点 Zadig**，执行完会自动恢复 `USBSTOR`。

3. **原始 `Backup.bin` 已安全备份并验证**
   - 路径：`c:\Antigravity document\a7r3_fw_v310\backups\Backup_ILCE7RM3_v310_orig.bin`
   - 大小：`1,277,738` 字节（约 `1.22 MB`）
   - SHA-256：`E0846E63C5D0870BA26C6AA033F5B8906D9631EDFAEB646EE45DA2A26DF66393`
   - 已通过 `pmca-console.exe print-backup` 验证可正常解析，确认初始地区 `CX62001_CN2`。

4. **3 项永久设置（`tweaks`）已写入并独立回读确认**
   - `recLimit`：**已启用**（无时长限制：`13h 01m 00s`，原为 `0h 29m 50s`）
   - `language`：**已启用**（`35 / 35 language slots enabled`，原为 `7 / 35`）
   - `palNtscSelector`：**已禁用**（关闭警告，`Disabled`）
   - `palNtsc`：保持 `PAL` 未改动（`usbAppInstaller` 保持已启用）。
   - 工具端同时保存了 `--undo` 撤销快照，且执行后 `Get-PnpDevice` 确认设备已恢复为 `USBSTOR`。

5. **6 个核心研究源码仓库已克隆至 `src\` 并完成审计**
   - 位置：`c:\Antigravity document\a7r3_fw_v310\src\`
   - 包含与实机状态：
     - `a7r3-experiment-diary`：完整 18 天中文实验与排障日记（**必读知识库**，含所有关键地址与坑点）；
     - `a7r3-boot-runtime`（139 文件）：`libIMDB.so` 纯数据扩展 + 60s 双槽 `boot-guard` + 拔电池冷启修复，**已实机验收**；
     - `a7r3-custom-shutter`：16ms 曝光钩子 + SD 卡自定义快门声 + 双队列连拍，**已实机验收**；
     - `a7r3-native-ui`（88 文件）：`View 0xFFC` 27 槽 C++ 虚表 + `WidgetServer` UTF-8 中文渲染，**已实机跑通**（当前仅为 6 行极简示例界面）；
     - `a7r3-full-touch`：主菜单/`Fn`/滑条全触控 + JPEG/RAW 双指捏合缩放，**核心链路已实机首通**（手感可优化）；
     - `a7r3-creative-look-lut`：Python 离线编解码完成（`5×9×9` 8-Bank 硬件 3D LUT），**尚未编写机内运行态切换模块**。

6. **底层渲染能力已核查 + 交叉编译链已一次编通**
   - 便携版官网 `Zig 0.17.1` 已解压到 `tools\zig\zig-x86_64-windows-0.17.1\zig.exe`（ZIP SHA-256 `B03F477A1943673E02ACA0F570E8030DFFD536CE1F45CBC4D3326EC31159562E`）。
   - 已使用 `.venv` Python + `Zig 0.17.1` 成功编译 `a7r3-native-ui` 基线产物到 `build\native-ui-baseline\`：
     - `liba7r_menu_product_v21.so`（`67,160 B`，SHA-256 `abc26339503b76f124de3e6629d6064b54ebdcafeb69614e5e8645bb4e98a1e5`，已自动 `DT_RELCOUNT=0` 修补）
     - `libproBC.so`（`3,480 B`）
     - `scene-current.elf`（`62,792 B`，静态 musl ARMv7，可直接只读探测真机活动视图）
   - 已扫描本地解包 `libObj.so`，确认除 `WidgetServer` 文字 `Label` 外，还原生导出了图像混合/矩形填充/内存纹理创建符号：
     - `_ZN2ux4core13GraphicsImage4copyEPvssS2_ssssNS1_9BlendModeE`
     - `_ZN2ux4core13GraphicsImage5clearEPvRKN6stella6CColorEssss`
     - `_ZN2ux6resmgr15ResourceManager11createImageERKN5libra16CreateImageParamEPNS2_9ImageDataE`
     - `_ZN12GEN_BarImage...` / `_ZN15GEN_CacheInsImg...`

7. **全新原创 `640×480` 菜单交互原型已生成（待用户审核定稿）**
   - 路径：`c:\Antigravity document\a7r3_fw_v310\ui_prototype\a7r3_menu_prototype.html`（36,076 字节，953 行，零外部依赖，HTML 解析检查通过）。
   - 支持鼠标点击与键盘 `↑↓←→` / `Enter` / `Esc`，含 5 大栏目（`速调` / `影像` / `显示` / `连接` / `系统`）与「取景 HUD 预览」。

---

## 三、完整工作区目录结构地图

根目录：`c:\Antigravity document\a7r3_fw_v310\`

```text
a7r3_fw_v310/
├── HANDOFF_FOR_CLAUDE.md                  # 本移交说明书
├── .venv/                                 # Python 3.13.17 虚拟环境 (pycryptodomex, pyyaml, pyusb, pywin32 等)
├── backups/
│   └── Backup_ILCE7RM3_v310_orig.bin      # 【严禁覆盖】原始 3.10 国行 Backup.bin 全量备份 (1,277,738 B)
├── build/
│   └── native-ui-baseline/                # a7r3-native-ui Zig 交叉编译基线产物 (.so, .elf, build-manifest.json)
├── extracted_pkg/
│   └── FirmwareData_ILCE7RM3V310.dat      # 从官方 .exe 提取的原始 UFU/FDAT 容器 (303,614,376 B)
├── src/                                   # sony-a7r3-research 6 个源码仓库
│   ├── a7r3-experiment-diary/             # 18 天工程日记与全套逆向地址/踩坑记录
│   ├── a7r3-boot-runtime/                 # 持久化底座、libIMDB 扩展、boot-guard、atomic publisher
│   ├── a7r3-native-ui/                    # View 0xFFC、WidgetServer、scene-current、Zig 构建脚本
│   ├── a7r3-full-touch/                   # ViewSystem+0x14 触控接管与回放双指缩放
│   ├── a7r3-custom-shutter/               # SD 快门音效、AudioIP 编解码、16ms GOT 钩子
│   └── a7r3-creative-look-lut/            # SR2SubIFD 解密与 CamCore 405点 8-Bank 3D LUT
├── tools/
│   ├── fwtool/                            # ma1co/fwtool.py
│   ├── Sony-PMCA-RE/                      # ma1co/Sony-PMCA-RE (也作为 keys import 本地来源)
│   ├── pmca-reloaded/                     # masterflai/pmca-re-reloaded v1.18.2 (pmca-console.exe)
│   ├── zadig-2.9.exe                      # 已验签备用 (当前无需手动用)
│   └── zig/zig-x86_64-windows-0.17.1/     # 便携版 Zig 0.17.1 (zig.exe)
├── ui_prototype/
│   └── a7r3_menu_prototype.html           # 原创 640x480 交互式菜单与 HUD 预览原型
└── unpacked/                              # 官方 v3.10 固件完整解包产物
    ├── config.yaml                        # model: 0x71030013, version: '3.10', CXD90045
    ├── updater.img_unpacked/              # 刷机环境脚本与 libupdaterbody.so
    └── firmware.tar_unpacked/
        ├── 0100_config/mount.conf         # 机内分区挂载映射表
        ├── 0110_backup/SYSASTRA-DSLR/CQ/  # 各地区默认预设模板 (CN1/CN2/J1/ALLLANG 等)
        ├── 0800_appli/tmp/images/         # 字体 (.ltt) 与图标字体 Sony_DI_Icons.ttf
        └── 0700_part_image/dev/
            ├── nflasha15_unpacked/        # -> 机内 /usr (300MB 分区, 实占 ~200MB): im.elf, libIMDB.so, libObj.so, viewUnified2..8.so, share/app/*.uxc, wifi-scripts/, wlan/, kmod/, scenario/
            ├── nflasha7_unpacked/         # -> 机内 /rootfs: libc-2.11.2.so, libstdc++.so.6.0.14, busybox (构建脚本 --fw-root 指向此目录)
            ├── nflasha3_unpacked/         # -> 机内 /system: vmlinux.bin, av-cam.bin (RTOS), bonobo.bin, initrd.img_unpacked
            └── nflasha5                   # -> 机内 /wbi (WBI1 休眠快照, 30.67 MB)
```

---

## 四、本机环境与必看避坑指南

1. **Shell 环境为 Windows PowerShell 5.1**：
   - 不支持 `&&` / `||`，请用 `;` 并检查 `$LASTEXITCODE`。
   - 压缩包解压避免使用慢速 `Expand-Archive`，本机有高速 `tar.exe`。
2. **TLS / 代理环境异常（务必注意，不要关闭校验）**：
   - 本机 Git 使用 `schannel` 时会报 `SEC_E_UNTRUSTED_ROOT (0x80090325)`；凡是执行 `git clone` / `git fetch` 必须带 **`-c http.sslbackend=openssl`**。
   - `pmca-console.exe` 访问 GitHub HTTPS 时会报 `UnknownIssuer`；如需再次导入东西优先使用本地文件。
3. **交叉编译命令标准模板（已在 Windows 实测通过）**：
   ```powershell
   $env:Path = 'C:\Antigravity document\a7r3_fw_v310\tools\zig\zig-x86_64-windows-0.17.1;' + $env:Path
   & 'c:\Antigravity document\a7r3_fw_v310\.venv\Scripts\python.exe' `
     'c:\Antigravity document\a7r3_fw_v310\src\a7r3-native-ui\scripts\build_ui_artifacts.py' `
     --fw-root 'c:\Antigravity document\a7r3_fw_v310\unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha7_unpacked' `
     --out-dir 'c:\Antigravity document\a7r3_fw_v310\build\native-ui-baseline'
   ```
   *(注：`inspect_ui_abi.py` 需指向上层含有 `libObj.so` 的 `nflasha15_unpacked\lib`；Windows 上解压 `ext2` 镜像丢失了 Linux 符号链接与权限位，如需打包/挂载完整文件系统做离线研究请参考原始镜像 `nflasha15` / `nflasha7`。)*
4. **WSL 状态**：当前本机未安装 WSL Linux 发行版（`wsl -l -v` 提示尚未安装）。目前靠 `Zig 0.17.1` 已可完成全部 ARMv7 交叉编译；若后续必须运行搭载原厂 `ld-2.11.2.so` 的 `qemu-arm` 沙箱测试或挂载 `ext2` 镜像，再与用户确认安装 Ubuntu WSL。
5. **相机 USB 连接提醒**：`pmca-console.exe` 提示进服务模式时建议相机菜单设为 **USB 连接 = 自动**（会话结束按提示选 MSC），否则固定大容量存储模式可能被相机拒绝二次切入服务模式。

---

## 五、防变砖红线与架构铁律（务必严格遵守）

以下全部来自 `src\a7r3-experiment-diary` 的实机血泪总结，编写或部署任何代码时必须死守：

1. **禁止修改任何原厂磁盘可执行代码段与内核**：不动 `uImage` / `vmlinux.bin`、`av-cam.bin`、`im.elf`、`libObj.so`、`viewUnified*.so` 的磁盘 `.text` 段。
2. **`DT_RELCOUNT = 0` 强制审计**：相机内置旧版 `glibc ld-2.11.2.so` 在 `.rel.dyn` 与 `.rel.plt` 不连续且 `DT_RELCOUNT != 0` 时，首次 PLT 调用会直接跳 `0x0` 导致整机 `SIGSEGV`。所有用 Zig 编译出的 `.so` 必须经 `elf_tools.py` 归零 `DT_RELCOUNT` 并禁止隐式全局构造函数。
3. **只读分区 `/usr` 原子替换保护**：向 `/usr`（`nflasha15`）写入或更新正被 `im.elf` 映射的文件（如 `libIMDB.so`）前，必须先用 `link()` / `linkat()` 保留旧 inode 硬链接计数 `nlink >= 1`，否则内核拒绝将 `/usr` 重新挂载回 `MS_RDONLY`（`EBUSY`）。
4. **动态盘符 `'A'..'Z'`**：绝对禁止硬编码 SD 卡盘符为 `A:` 或 `B:`，必须通过 `Fsys_GetDriveLetter("/dev/mmcb")` 动态解析并校验介质状态。
5. **色彩管线防污染**：涉及硬件 3D LUT 或色彩矩阵修改时，**必须**挂接电源/退出生命周期 Hook，在关机或进休眠（`LO_INACT`）前将状态还原为原厂默认，防止异常参数被索尼自动落盘写入 `Backup.bin`。
6. **拔电池冷启动兼容**：主板彻底断电后首次冷上电，功能包 `START` 前会先收到早期 `LO_INACT`，必须走兼容电源域恢复路径（参考 `a7r3-boot-runtime` 的 `native_inact_act`），避免被误判崩溃触发回滚。

---

## 六、下一步推进路线（供 Claude 直接按序执行）

### Step 1：与用户确认菜单视觉与功能原型
- 请用户先在浏览器打开 `ui_prototype\a7r3_menu_prototype.html` 反馈修改意见（布局、卡片增删、交互细节），原型定稿后再开始 C/C++ UI 编码。

### Step 2：首次实机只读探测（纯只读 + 零持久化修改）
- 在运行任何自研 `.so` 之前，先进入 `pmca-console.exe serviceshell` 做三件事：
  1. 只读核对真机 `/usr/bin/im.elf`、`/usr/lib/libIMDB.so`、`/usr/lib/libObj.so` 的 SHA-256 与本地解包版完全一致，并检查 `df -h`（`/usr` 剩余空间）与 `free`（运行内存）；
  2. 参考 `a7r3-usb-senser` / `a7r3-boot-runtime/loader-canary` 验证最安全的临时内存探测通道（如 `libsencore.so` `commandNNNN` 或 `/tmp` 临时运行静态二进制 `scene-current.elf`）；
  3. 跑一次只读 `scene-current.elf`，采集这台实机的 `ViewManager` / `WidgetServer` 实时对象树快照作为后续开发的真机基准。

### Step 3：实现全新原创现代菜单（纯 RAM 调试）
- 基于 `a7r3-native-ui` 的 `View 0xFFC` 框架 + `libObj.so` 导出的 `ux::core::GraphicsImage`（`copy(..., BlendMode)` / `clear(...)`）+ `WidgetServer` UTF-8 字库，反编译确认 `GraphicsImage` / `ResourceManager::createImage` 的精确调用约定与线程锁约束后，实现 `640×480` 现代卡片菜单，并研究接管 `MENU` 按键（同时保留跳转原厂 `ViewMenu 0xAA` 的兜底入口）。

### Step 4：逐个接入各功能模块（每个单独在纯 RAM 跑稳后再叠加）
1. **5GHz Wi-Fi 提速**：审计 `nflasha15_unpacked\wifi-scripts\`（`run_single_p2p.sh` / `run_supplicant.sh` / `setwifi.sh` / `start_dhd.sh`）与 `bcm4339.bin`，通过纯内存挂载或运行时脚本切换 5GHz 非 DFS 信道测试；
2. **全界面触控 + 双指缩放**：基于 `a7r3-full-touch` 编译测试并优化回放捏合缩放手感；
3. **自定义快门音效**：基于 `a7r3-custom-shutter` 编译并接入新菜单槽位；
4. **自定义取景 HUD（遮幅线 / 暗红夜景 / 防降亮）**：在取景图层与亮度策略控制点实机调试；
5. **长曝 14-bit RAW + 机内景深合成**：逆向定位用户态长曝位深限制与对焦步进+快门联动控制接口；
6. **CamCore 硬件 3D LUT**：将 `a7r3-creative-look-lut` 的编解码器移植到 C 并挂接机内安全下发+关机复位逻辑。

### Step 5：全部稳定后合入持久化底座（换电池不掉）
- 仅当 Step 3～4 全部经过连拍、录影、回放、软开关机、拔电池冷启动压力测试无异常后，再基于 `a7r3-boot-runtime` 部署 `libIMDB.so` 持久化入口与 `a7r-boot-guard`（必须加上 **SD 卡根目录检测 `DISABLE_MODS` 空文件一键跳过所有魔改** 的物理应急开关）。
