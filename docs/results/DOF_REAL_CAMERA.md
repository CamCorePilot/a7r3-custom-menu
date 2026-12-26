# 景深包围原厂直驱与真机实测（2026-12-20）

## 1. 核心技术方案

弃用早期 BLE `NEAR/FAR` 按住 2.5 s 的定时开环方案（`dofstep25`），改用 `viewUnified2.so` 原厂静态导出函数：

- **`CmnViewModelWrpCameraWPHFocusDrive::setFocusWaterHousing(signed char arg1, int arg2)`**
  - `arg1` 为 8 位有符号整数档位号（不支持小数如 `4.5`；`-1` 被固件拒绝；`arg1=4` 实测舒适且对称）
  - `arg2` 为方向：`0` = 近（NEAR），`1` = 远（FAR）
- **`CmnViewModelWrpCameraFocus::getFocusDistance()`**
  - 离线 QEMU 恒返 `0xffffffff`，**真机可读且单调可逆**
  - 闭环判定每次步进到位停稳；回中心时按 `DS_DEADBAND=1` 收敛到 `ds_center`（含 `ds_stuck>=2` 与 `ds_ret_max` 防死循环；`getFocusDistance() < 0` 时自动退化为开环固定步数）
- **实测最终参数**（`dof-swh-v7`）：`DS_ARG1=4`、`DS_REPS=1u`、`DS_WAIT2_TICKS=0u`（0 s）、`DS_S1_TICKS=1u`（0.1 s）、`DS_S2_TICKS=5u`（0.5 s）、`DS_WALL_TICKS=6u`（0.5–0.6 s 撞墙早停）、`DS_POLL_MAX=12u`（1.2 s）、`DS_OPENLOOP_TICKS=8u`（0.8 s）、`DS_DEADBAND=1`
- **撞墙早停与限位死区爬出**（`build/dof-swh-v7-src/menu-ui/product.c`）：
  - `leg=0`（往近）撞墙 1 次即停，不再往 `0xfa (250)` 死区里多顶，并置 `ds_near_wall=1`；
  - `leg=2`（往远）若刚刚近端撞过墙，最多允许连续 `5` 次 `dswrty` 爬出 `250` 死区，一旦移动成功立刻清零 `ds_near_wall`；正常不撞墙时零额外耗时。
- **日志增强**（`v2-src` 起）：将 `dscall`/`dspos` 改为 `mp_trace_f` 并新增 `dsd0`/`dswrty`/`dswall`，可直接落盘记录每次调用前距离、参数、返回值、结束距离与耗时 tick。

## 2. 真机实测对比（同口径「各 3 张」，共 7 张）

| 版本 | 方案 | 首张→末张 | 含回中心 | 单步均值 | 回中心误差 | 日志文件 | 结论 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `dofstep25` | 定时按键法 | `41.564 s` | `51.518 s` | `5.333 s` | 无闭环 | `trace_dof_swh_v1.txt`（历史段） | 旧基线（保留未动） |
| `dof-swh-v1` | `arg1=3 × 2` | `21.990 s` | `26.250 s` | `2.900 s` | `0 / 0` | `dumps/s1/trace_dof_swh_v1.txt` | 稳定备选（保留未动） |
| `dof-swh-v2` | `arg1=6 × 1` | `16.517 s` | `19.589 s` | — | `+81 / -39` | `dumps/s1/trace_dof_swh_v2.txt` | 淘汰（近端撞墙 `250` + 远端飞至 `0xffffffff`） |
| `dof-swh-v3` | `arg1=5 × 1` | `17.227 s` | `19.826 s` | `2.138 s` | `0 / 0` | `dumps/s1/trace_dof_swh_v3.txt` | 可用，但 `0.30 m` 起点近端 2 格触限位 `250` |
| **`dof-swh-v4`** | `arg1=4 × 1`（保守等待） | `14.890 s` | `17.469 s` | `2.100 s` | `0 / 0` | `dumps/s1/trace_dof_swh_v4.txt` | 稳定回滚备选（保留未动） |
| `dof-swh-v5` | `arg1=4 × 1` + 撞墙早停 + `WAIT2=0/S1=1` | **`12.689 s`** | **`15.309 s`** | **`1.730 s`** | `0 / 0` | `dumps/s1/trace_dof_swh_v5_ok.txt` | 提速通过（快 **3.37×**），但起点 `250` 时远端被误判撞墙 |
| `dof-swh-v6` | `v5` + 两侧均 `dswrty` 1 次 | — | — | — | — | `dumps/s1/trace_dof_swh_v6.txt` | 发现 `leg=0` 多顶 1 次会加深 `250` 死区，2 次重试仍未爬出 |
| **`dof-swh-v7`** | **`v5` + `leg=0` 1 次即停 + `leg=2` 限位最多 5 次爬出** | **`~12.7 s`** | **`~15.3 s`** | **`~1.73 s`** | 用户实测成功 | `dumps/s1/trace_dof_swh_v7.txt`（轮转截断仅剩启动段） | **最终定稿** |

> 注：`v5` 首次测试曾因 SD 卡写脏报“正在修复错误 / 写入数据失败”，相机内格式化后恢复正常（复测 `trace_dof_swh_v5_ok.txt` 中「各 3 张」和「各 5 张」全部零漏拍、零误差）。`v7` 拍摄后因 `/tmp/a7r_trace.txt` 超过 `150 KB` 触发 `tr_line` 自动截断，本次拉回文件仅含 9 行启动记录，但用户已在真机确认贴墙 `250` 爬出并拍完远端成功。

### `dof-swh-v4` 距离晶格与耗时细节
- 起始中心 `dsctr = 0x12f`（303）
- 近腿去程：`303 → 287 → 275 → 263`；回程：`263 → 275 → 287 → 303`（`2.537 s`，误差 `0`）
- 远腿去程：`303 → 320 → 342 → 365`；回程：`365 → 342 → 320 → 303`（`2.565 s`，误差 `0`）
- 全部 12 次 `setFocusWaterHousing(4, dir)` 均在 `4 tick`（`0.4 s`）内停稳，零超时、零漏帧（`dsend 00000000 00000000 00000007`），结束后已自动恢复 `MF`（`0x11 -> 0`）与辅助放大开关（`0xf0 -> 1`）。
- 按单步均值 `2.100 s` 推算：各 2 张 `~10.5 s`、各 5 张 `~24 s`、各 10 张 `~48 s`。

### `dof-swh-v1` 实拍照片核对
目录 `景深合成/` 中留有 `dof-swh-v1` 拍摄的 `DSC00936`–`DSC00942`（ARW+JPG 共 7 对，EXIF `15:37:15` → `15:37:38`）：中心 `DSC00936.JPG` 为 `18.25 MB`，近1/远1 `16.32` vs `16.38 MB`（`+0.40%`），近2/远2 `13.66` vs `13.70 MB`（`+0.24%`），近3/远3 `12.62` vs `12.98 MB`（`+2.86%`）。

## 已知边界
- 仅在单一镜头下验证了 `arg1=4`（含 `0.30 m` 正常组、各 5 张撞墙组及贴墙 `250` 爬出成功）；无穷远端、`各 10 张` 长序列及其他镜头尚未实测。
- `remount,rw /usr` 时内核提示 `EXT2-fs (nflasha15): warning: mounting unchecked fs, running e2fsck is recommended`，当前未执行 `e2fsck`。
- `trace_dof_swh_v7.txt` 本次因 `/tmp/a7r_trace.txt` 超过 `150 KB` 自动轮转截断，未保留 `dswrty` 实际重试次数；若需精细统计不同镜头的限位死区重试次数，可清空 `/tmp/a7r_trace.txt` 后重测一次。
- 若未来需要多档步幅，可在 `build/dof-swh-v7-src/` 中将 `arg1` / `reps` 做成菜单选项或配置文件读取。
