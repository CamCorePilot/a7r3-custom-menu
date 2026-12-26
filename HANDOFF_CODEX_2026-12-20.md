# 移交文档（Codex 接手用）— Sony A7R III FW 3.10 第三方优化项目

- **生成时间**：2026-12-20
- **工作区**：`c:\Antigravity document\a7r3_fw_v310`
- **目标设备**：Sony ILCE-7RM3（A7R III），FW 3.10（国行 `CX62001_CN2`）
- **历史细节参考**：[README.md](./README.md)、[HANDOFF_DOF_SWH_FINAL_2026-12-20.md](./HANDOFF_DOF_SWH_FINAL_2026-12-20.md)

---

## 1. 当前真机与源码状态速览

| 维度 | 状态 | 关键标识 |
| --- | --- | --- |
| **真机在线运行版本** | 景深包围定稿 `dof-swh-v7` | `build/dof-swh-v7/liba7r_menu_product_v21.so`（`160,392 B`，SHA1 `0a8c7a76541cdfc7d7b5799967c66f8eb52b498a`） |
| **真机文件系统与回退基线** | `/usr` 为 `ext2 (ro,relatime,errors=continue)` | `.good` SHA1 `91a8826d273274cae7026530df0ee67ce2b0b45b` |
| **主源码树 `src/a7r3-native-ui/`** | 已合入 `dof-swh-v7` + 已精简菜单 + **已离线实现 `Wi-Fi 5GHz提速` 和 `自定义快门音`** | `V7_ITEM_COUNT=208`、`V7_OPTION_COUNT=605`、`7 EXT` |
| **最新待测构建产物（未刷真机）** | `build/dof-swh-v8-w5g/liba7r_menu_product_v21.so` | `165,340 B`，SHA1 `9e983dd95521fbde34596ef8ce08c307ab96bb23`，SHA256 `07bb4fa534c6fe262ecd02446417418e1f6f8b1ac9be07c8b605e7046d64adbc` |
| **保守回滚备选** | `build/dof-swh-v4/`、`build/dof-swh-v7/` | 均未被覆盖，可随时原子回滚 |

> 当前阶段仅在离线完成 `dof-swh-v8-w5g` 的实现、单测、编译与审计，**尚未刷写实体相机**。

---

## 2. 已完成进展

### 2.1 景深包围（`A7_DOF_SWH`）已真机定稿
- `v1` → `v7` 全程实测并归档至 [HANDOFF_DOF_SWH_FINAL_2026-12-20.md](./HANDOFF_DOF_SWH_FINAL_2026-12-20.md)。
- 最终参数：`DS_ARG1=4`、`DS_REPS=1u`、`DS_WAIT2_TICKS=0u`、`DS_S1_TICKS=1u`、`DS_WALL_TICKS=6u`。
- `v7` 逻辑：近端 `leg=0` 撞墙 1 次即停并置 `ds_near_wall=1`；换向远端 `leg=2` 若近端撞过墙则最多允许 `5` 次 `dswrty` 爬出 `250` 死区（移动成功立即清零）。真机贴墙 `250` 已实测成功拍完远端。
- 主源码树 `src/a7r3-native-ui/` 此前已验证可字节级复现 `v7`（SHA1 `0a8c7a76541cdfc7d7b5799967c66f8eb52b498a`）。

### 2.2 工程收口与工具链整理
- 已修复 `.venv/pyvenv.cfg`（指向 `%USERPROFILE%\AppData\Local\Programs\Python\Python313`，Python 3.13.17，含 `capstone`，不含 `unicorn`/`elftools`）。
- 新增 [tools/svc_direct.py](./tools/svc_direct.py) 并升级 [tools/deploy_so.py](./tools/deploy_so.py)（支持 `--direct` 免重复 `driver bind` + 自动 `sync; reboot`），已通过自检与 `tools/test_deploy_so.py`（7 项测试）。
- 根目录 699 个历史草稿与旧文档已归档至 `archive/root_cleanup_2026-12-20/` 与 `archive/docs_history_2026-12-20/`；旧 `menu-ui` 备份于 `archive/src_backup_2026-12-20/menu-ui/`。

### 2.3 菜单精简与剩余 7 个 `EXT` 项现状
已从主源码树移除 **`取景HUD遮幅`**、**`解除自动降亮`**、**`星空暗红滤镜`**（`211/613/10 EXT` → `208/605/7 EXT`），已同步更新 `v7_menu_data.c/.h`、`menu-ui/graphics.c` 与 `tests/test_v7_menu_data.c`。

| # | idx | 菜单项 | 当前状态 | 备注 |
| --- | --- | --- | --- | --- |
| 1 | 21 | 景深合成 | **已定稿上线** | 真机运行 `dof-swh-v7` |
| 2 | 37 | 长曝14位RAW | **暂缓（最后再做）** | 社区依赖内核模块 `a7r3_fl4.ko`；用户要求最后再说 |
| 3 | 38 | 硬件LUT色彩 | **已接通** | `A7_LUT_MENU` + `LB_RESIDENT` + `LB_WATCH`；星空暗红滤镜改用 LUT 实现 |
| 4 | 48 | 自定义快门音 | **离线已接通，待真机测** | 映射 `关->0`, `胶片->2(SD槽位1)`, `电子->3(SD槽位2)`, `自定义->1(重刷SD)` |
| 5 | 140 | 回放捏合缩放 | **维持常开，不做开关** | 在 `src/a7r3-full-touch` / `A7TBM001` 清单内 |
| 6 | 154 | Wi-Fi 5GHz提速 | **离线已实现，待真机测** | 纯 RAM Hook `libNetService.so`（`-DA7_WIFI5G`） |
| 7 | 178 | 全界面触控 | **维持常开，不做开关** | 在 `src/a7r3-full-touch` / `A7TBM001` 清单内 |

### 2.4 本轮刚完成的纯离线开发（`dof-swh-v8-w5g`）
1. **`libNetService.so` 5 GHz 控制链路逆向实锤**：
   - `nflasha15_unpacked\bin\im.elf` 引用 `libIMDB.so`，`libIMDB.so` 按需加载 `libNetService.so`，与本 `.so` 同进程。
   - `NsP2PStartGroupOwner`（`0x5da10`）硬编码了多处 2.4 GHz 限制：
     - `NsMiscSetGOBand(1)`
     - `NsMiscGetGOFreqFromBackup()`（读 Backup ID `0x013e0022`）
     - `NsMiscIsSupportChannel(1, ch)`（只放行 1..13 信道，**单 Hook `Backup_read` 会在这里退回 2.4 GHz**）
     - `NsMiscRandomSelectFreq(mode, 1)`
     - `WSGoStart(ifname, freq)` → `IsNeedScanForACS`（`0x8427c`）在 `freq > 2411 MHz` 时跳过 2.4 GHz 改频 → `P2P_GROUP_ADD freq=...`
   - 原厂 `NsMiscIsSupportChannel` 的 5 GHz 白名单表在 `VA 0x8e730`：`[36, 40, 44, 48, 149, 153, 157, 161, 165]`。
   - `libNetService.so` 的 `.got` 位于 `PT_LOAD flags=0x6`（无 `PT_GNU_RELRO`），且安装时仍会调 `mprotect(RW)` 兜底。
   - 固件 `share/network/nvram/high/bcm4339_H_01..15.txt` 含完整 5 GHz 射频校准表（`ccode=XR`, `aa5g=1`）。
2. **新增 [wifi5g.h](./src/a7r3-native-ui/menu-ui/wifi5g.h) / [wifi5g.c](./src/a7r3-native-ui/menu-ui/wifi5g.c)**：
   - 强制校验 5 个函数前 16 B FW 3.10 指纹（`NsP2PStartGroupOwner`、`NsMiscGetGOFreqFromBackup`、`NsMiscIsSupportChannel`、`NsMiscRandomSelectFreq`、`WSGoStart`），任意 1 B 不匹配立即拒绝改写 GOT。
   - 原子替换 7 个 GOT 槽：`Backup_read`（`0x0a7228`）、`Backup_write`（`0x0a7fb0`，吞掉 `0x013e0022` 写回保证零 Flash/NVRAM 写入）、`NsMiscSetGOBand`（`0x0a8e34`）、`NsMiscGetGOFreqFromBackup`（`0x0a8404`）、`NsMiscIsSupportChannel`（`0x0a7d8c`）、`NsMiscRandomSelectFreq`（`0x0a7670`）、`WSGoStart`（`0x0a8ab8`）。
   - 内部 5 个原函数直接用 `base + (off | 1u)`（Thumb 入口），规避 lazy PLT resolver 递归；外部 `Backup_read`/`Backup_write` 优先 `dlsym(0, ...)`。
   - 选项语义：`0=自动`（原样透传原厂行为）、`1=CH149`（`5745 MHz`）、`2=CH36`（`5180 MHz`）。
3. **更新 [product.c](./src/a7r3-native-ui/menu-ui/product.c) 与 [build_ui_artifacts.py](./src/a7r3-native-ui/scripts/build_ui_artifacts.py)**：
   - 接入 `-DA7_WIFI5G`：开机读取 `/setting/a7r_wifi5g_opt`（1 B）；若 `opt != 0` 且未挂钩则每约 2 s 轮询 `dl_iterate_phdr`，挂钩完成或遇 `BAD_SIG`/`BAD_PROT` 即停表；`w5g_menu_set` 在 `opt != 0 && !installed` 时主动调 `schedule()`；`qe_texts()` 选中该项时显示挂钩状态。
   - 接通 `自定义快门音`（复用 `s.audio` / `s.page` 与 `liba7r_capture_fresh_v12.so`）：`0=关 -> asset=0`、`1=胶片 -> asset=2`（SD 槽位 1 `A7R3MOD/MEOW1.BIN` 或 `SOUND1.BIN`）、`2=电子 -> asset=3`（SD 槽位 2 `FOCUS1.BIN` 或 `SOUND2.BIN`）、`3=自定义 -> asset=1`（重刷 SD 资产）；提交后调 `schedule()` 推进 `mat_tick` 至终态。
   - 说明：菜单选项文案暂未改动（`胶片/电子` 实际指向 SD 卡槽位 1/2，并非机身内置音色）。
4. **新增 [test_wifi5g.c](./src/a7r3-native-ui/tests/test_wifi5g.c) 并接入 [run_all_tests.py](./src/a7r3-native-ui/tests/run_all_tests.py)**：
   - 修复了 64 位宿主 UBSan 捕到的未对齐 8 B 读写问题（`#if __SIZEOF_POINTER__ == 4` 在 ARM32 保持 `__atomic_*`，宿主 64 位走 `__builtin_memcpy`）。
5. **离线验证与审计结果（全过）**：
   - WSL `CC=gcc python3 tests/run_all_tests.py`（ASan + UBSan）：Python `unittest` 3/3 OK；`test_audio_transaction`（1714）、`test_page`（3731）、`test_map_reader`（77）、`test_control`（35）、`test_menu_snapshot`（8）、`test_wifi5g` 全绿。
   - WSL `test_v7_menu_data.c`：`5 cats, 26 groups, 208 items (123 enum, 78 action, 7 EXT), 605 options, 9 quick` 通过。
   - `build/dof-swh-v8-w5g/liba7r_menu_product_v21.so` 审计：`165,340 B`，`dt_relcount_patched: [[1175, 0]]`，`needed`/`exports`/`imports` 与 `v7` 完全一致（零新增依赖/导入），必含字符串齐全，已删除的 3 个旧菜单项字符串零残留。

---

## 3. 接下来要干的事情（按优先级）

### P0：刷写 `dof-swh-v8-w5g` 上真机验证（等用户插相机并确认）
1. 原子部署（带 `--direct` 免重复 `driver bind` 并自动重启）：
   ```powershell
   .\.venv\Scripts\python.exe tools\deploy_so.py build\dof-swh-v8-w5g\liba7r_menu_product_v21.so --direct
   ```
2. **验证菜单精简**：确认列表中已无 `取景HUD遮幅` / `解除自动降亮` / `星空暗红滤镜`，且 `景深合成` 仍正常工作。
3. **验证 `Wi-Fi 5GHz提速`**（建议顺序：**先 `CH36`，再 `CH149`**）：
   - 原因：`wifi-test.sh` 中出现过 `cfg80211.ko ieee80211_regdom=JP` 示例；若真机运行在 JP 监管域下可能会拦截 `CH149 (5745 MHz)` 而放行 `CH36 (5180 MHz)`。
   - 在菜单中切到 `CH36`，进入手机传图/遥控开热点，检查手机连接频段与协商速率（`72 Mbps` → 最高 `433 Mbps`），再实测一次传图实际吞吐。
   - 拉回 `/tmp/a7r_trace.txt` 核查关键字：`w5boot` / `w5mo` / `w5opt` / `w5ins`（确认挂载成功、无 `w5err`）、`w5bkr` / `w5bkw`、`w5frq`、`w5go`（看原频率与目标频率）。
   - 如果 `libNetService.so` 挂钩成功但 `wpa_supplicant` 仍停留在 2.4 GHz 或报错，再排查 `p2p.conf` 的 `p2p_oper_reg_class=81`、真机 `iw reg get` / `cfg80211` 监管域以及 `libNetService.so` 是否有未 Hook 的其他 `GOStart` 路径。
4. **验证 `自定义快门音`**：
   - 分别测试 `关`、`胶片`、`电子`、`自定义`，拉日志核查 `audw <opt> <asset> <rc>`。
   - 若真机提示“音频后端未就绪”或返回错误码（如 `MAT_CLOSED` / `MAT_OWNER`），排查真机当前是否已加载 `/usr/lib/liba7r_capture_fresh_v12.so` 以及 `s.audio.report.owner_tid` 是否已绑定。
   - 若真机工作正常，可按用户意愿决定是否把菜单选项名从 `["关","胶片","电子","自定义"]` 改成更贴切的名字（如 `["关","音效1","音效2","重刷SD"]`）。
5. **异常回滚**：若 `v8-w5g` 任何问题影响使用，直接回滚定稿 `v7`：
   ```powershell
   .\.venv\Scripts\python.exe tools\deploy_so.py build\dof-swh-v7\liba7r_menu_product_v21.so --direct
   ```

### P1：真机验收后的小收口
- 确认 `w5g_opt` 在关机重启后是否按预期恢复、以及切回 `自动 (0)` 后 Wi-Fi 热点是否完全回到原厂 2.4 GHz。
- 顺便留意 `product.c` 的 `tr_line` 日志文件达到 `150 KB` 时会触发自动截断（`dof-swh-v7` 曾只剩 424 B）；如后续真机排障需要更长日志，先拉取备份再操作。
- 同步更新 `README.md` 与新的验收交接文档。

### P2：最后再考虑
- **`长曝14位RAW`**（`idx=37`）：用户明确要求**最后再说**；如需推进，需先确认社区 `a7r3_fl4.ko` 方案与内核版本匹配性及安全风险。

---

## 4. 常用命令速查

- **WSL 全量回归 + 菜单表校验**（PowerShell 5.1 安全写法，避免 `<<'EOF'`）：
  ```powershell
  @'
  cd "/mnt/c/Antigravity document/a7r3_fw_v310/src/a7r3-native-ui"
  CC=gcc python3 tests/run_all_tests.py
  gcc -std=c11 -O1 -g -Imenu-ui menu-ui/v7_menu_data.c tests/test_v7_menu_data.c -o /tmp/test_v7_menu_data
  /tmp/test_v7_menu_data
  rm -f /tmp/test_v7_menu_data
  '@ | wsl -e bash -c "sed '1s/^\xef\xbb\xbf//' | tr -d '\r' | bash"
  ```
- **交叉编译新版本（务必输出到新目录，勿覆盖 `v7`）**：
  ```powershell
  .\.venv\Scripts\python.exe "src\a7r3-native-ui\scripts\build_ui_artifacts.py" --fw-root "unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha7_unpacked" --zig "tools\zig\zig-x86_64-windows-0.17.1\zig.exe" --out-dir "build\dof-swh-v8-w5g" --define A7_LUT_MENU --define LB_RESIDENT --define LB_WATCH --define A7_DOF_SWH --define DS_ARG1=4 --define DS_REPS=1u --define DS_WAIT2_TICKS=0u --define DS_S1_TICKS=1u --define A7_WIFI5G
  ```
- **部署与独立拉日志**：查看 [tools/deploy_so.py](./tools/deploy_so.py) 与 [tools/svc_direct.py](./tools/svc_direct.py) 用法（`deploy_so.py <so> --direct`）。

---

## 5. 硬性约束与避坑提醒

1. **禁止覆盖 / 禁止刷写目录**：
   - 不覆盖定稿/历史对照目录：`build/dof-swh-v7/`、`build/dof-swh-v4/`、`build/dof-swh-v1/`、`build/dofstep25/`。
   - 禁止刷写：`build/fxmenu14/`、`build/fx-src/`、`build/camera-dof-ready/`。
2. **真机安全红线**：
   - 不修改原厂磁盘可执行文件与原厂 NVRAM/Backup；不对 `/usr` 执行 `e2fsck`。
   - 部署必须走原子替换 + 双 `sha1sum` + 校验 `.good`（`91a8826d273274cae7026530df0ee67ce2b0b45b`）+ `/tmp/a7r_menu_ok` + `sync`。
   - 不碰 `src/a7r3-full-touch` 与 `/usr/lib/a7r_touch_boot_v1.bin`（`A7TBM001` 签名清单）。
3. **环境坑**：
   - Windows PowerShell 5.1 不支持 `&&` / `||` / `<<'EOF'`；复杂 Python 脚本建议写 `.py` 文件执行，不要在 `-c` 里深层嵌套引号。
   - WSL 无 `arm-linux-gnueabi-objdump`，ARM/Thumb 反汇编用 `.\.venv\Scripts\python.exe` + `capstone`。
   - `term_off()` 后立即重连可能报 `Win32 error 433`，等 2 秒重试；偶发 USB limbo（`pnputil` 看不到 `VID_054C`）需物理拔插一次 USB。
4. **未检查与合规风险**：
   - 尚未真机确认 `cfg80211` 监管域（`JP`/`CN`）、`wpa_supplicant` 对显式 `freq=5180/5745` 与 `p2p_oper_reg_class=81` 的交互、以及 `liba7r_capture_fresh_v12.so` 在线状态。
   - 5 GHz 协商速率提升不等于实际拷图吞吐等比例提升，且解锁 5 GHz 信道需遵守所在地区无线电法规。
   - `aud_msg_ticks` 在 `qe_texts()` 里按 `draw()` 次数递减（沿用 `g_lut_msg_ticks` 既有模式），非精确 3 秒。
