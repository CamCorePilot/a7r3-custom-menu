# 移交说明：V7 菜单「景深合成」机内对称包围（最终版）

日期：2026-12-15 深夜　状态：**真机完全验证，功能冻结**
当前部署：`build/dofstep25/liba7r_menu_product_v21.so`　sha1 **`fcc4d25261f02cc5aab724b51c89591751384818`**
回滚点：`.good` = `91a8826d273274cae7026530df0ee67ce2b0b45b`（无景深功能的稳定 LUT 版）

---

## 1. 功能规格（用户验收口径）

菜单「景深合成」选项：**关 / 各2张 / 各3张 / 各5张 / 各10张**（每侧 K 张，总张数 = 2K+1）。

工作流：
1. 选 K 档位 → 菜单自动关闭，进入布防等待（10 分钟超时自动取消）
2. 用户对焦到主体**中间点**，按一次**物理快门** → 这张 = 序列中心帧
3. 松开快门瞬间自动开始：
   - 近腿：NEAR 步进 ×K，每步拍 1 张
   - FAR 静默回移 K 步（不拍，回到中心）
   - 远腿：FAR 步进 ×K，每步拍 1 张
   - NEAR 静默回移 K 步（不拍，**焦点回到中心**）
4. 任意时刻按 MENU 立即中止（释放所有按键并恢复设置）

帧间隔 ~2.2 秒（含 2.5s 步进按住的模式下约 4s/帧），原单程版为 4.4s/帧。

## 2. 已验证的核心机制（全部有真机 trace/用户确认）

### 2.1 输入注入（OSAL 邮箱）
- `dlsym(0,"osal_valloc_msg_wait")` / `dlsym(0,"osal_snd_msg")` 在主进程全局符号表命中（真机 trace `dofsym 00008fb4 00008fe4`）
- 16 字节消息投递到 InfraInput 邮箱 `0x007a0020`：`msg[-1]=tag(0)`、`msg[0]=键码`、`msg[2]=状态(1按/0放)`、`msg[3]=参数`
- 逆向证据：`libObj.so` `snd_InfraInputEvent_to_InputServant`@0x3c00b0 与 `libBTUtils.so` `SendEvtToInput`@0x3220 同构

### 2.2 键码（真机裁决）
| 键 | 值 | 结论 |
|---|---|---|
| S1 半按 | `0x1c000004` (BLE) | ✅ 可重复触发快门 |
| S2 全按 | `0x1c000005` (BLE) | ✅ 同上 |
| FAR 步进 | `0x1c000009` (BLE) | ✅ 可重复驱动马达，MF 放大居中（用户接受） |
| NEAR 步进 | `0x1c00000a` (BLE) | ✅ 对称序列中验证工作 |
| UM_CONNECTOR S1/S2 | `0x0a00001d`/`0x0a00000c` | ❌ 只触发首次快门，**勿回退** |
| UM FAR | `0x0a000026` | 可驱动但放大缩角落，弃用 |
| JACK_REMOTE | `0x0a00000a` | ❌ 不解决重复快门（已证伪） |

### 2.3 物理快门检测（等触发）
- 物理键**不经过** ViewSystem 输入桥；SD 卡**不在** Linux `/proc/mounts`（计数方案不可行）
- 正确通道：`InfraInput::GetInstance` + `GetPhyKeyStatus(key,out)`（`libObj.so` 导出）
- 空闲 rc=`0x07041ef0`，按压时 rc 在 `0/15619bbc/18401258/...` 间跳动（trace_0433 @283.983s 精确翻转）
- 判定：轮询 `0x1f4`(KEY_TACT_FOCUS)+`0xa7`(KEY_TACT_CAP) 双键线，**连续 2 次 rc==0 记按下，松开边沿触发**
- 陷阱：进等待 ~1.2s 内有**瞬态假 rc==0**（菜单关闭残留，2/2 复现）→ **布防 2 秒**（`db_t<20` 只观察）
- 只轮询 0x1f4 会漏真实按压（dofwait3 实测），必须双键线

### 2.4 快门排队行为（实验 E 裁决）
相机对忙时到达的 S2 是**排队**（缓冲吸收写卡，就绪即拍），不是静默丢弃——**卡速不是瓶颈**（用户洞察，已证实）。S2 长按=排队窗口；`wait 0.6s + S2 长按 0.5s` 下 11/11 文件全齐。

## 3. 代码位置与常量

### 3.1 修改的文件
| 文件 | 改动 |
|---|---|
| `src/a7r3-native-ui/menu-ui/product.c` | `A7_DOF_BRACKET` 状态机（~240-400 行）；`v7_write_opt` 钩子（idx==db_item()）；`DOF_ALIVE()`；`timer_callback` 调 `db_tick()`；SD 卡辅助函数改为 `#if defined(A7_DOF_PROBE)||defined(A7_DOF_BRACKET)` |
| `src/a7r3-native-ui/menu-ui/v7_menu_data.c` | `v7_items[21]` 景深合成 value=0(关)；options[194..198] = 关/各2张/各3张/各5张/各10张；提示行 "对好中间点按快门，先近后远各K张，回中心" |
| `tools/svc/senser_session.py` | 新增 `usb_cycle()`（PnP 禁用/启用相机节点）+ `from_msc()` 内部两次重试+升级（对 limbo 态无效，见 §6） |
| `tools/svc/svc_auto.py` | `start_daemon` READY 等待 90→240s（容纳恢复流程） |

### 3.2 关键常量（product.c 头部 `#ifndef` 块，可 -D 覆盖）
```c
DB_KEY_S1 0x1c000004u   DB_KEY_S2 0x1c000005u
DB_KEY_FAR 0x1c000009u  DB_KEY_NEAR 0x1c00000au
DB_TAG 0u               DB_MF_VAL 6          /* proc 17 MF；240=辅助放大在 phase1 置 0 */
DB_WAIT2_TICKS 6u       /* 步进释放后等待(含0.3s稳定)；E:8 已验证 */
DB_S2_TICKS 5u          /* S2 长按排队窗口；E:8 已验证 */
DB_STEP_TICKS 25u       /* 对焦键按住时长=步幅S: 2.5s（用户锁定）；去/回程必须同值防漂移 */
/* 布防: db_t>=20 (2s)；超时: db_t>=6000 (10min) */
```
K 表：`ktab[5]={0,2,3,5,10}`（db_request 内，与 v7_menu_data options 对应）。

### 3.3 状态机相位（db_tick）
```
1  等菜单关+存设置切MF+关辅助放大 → 7
7  布防2s后轮询物理快门，松开边沿→近腿开始；MENU(view_live)→中止
5  四腿决策+步进键按下(帧一释放立即按，与写卡并行)
6  步进键释放(DB_STEP_TICKS)→2
2  等待(DB_WAIT2_TICKS)→S1 按下→3
3  3 tick→S2 按下→4
4  DB_S2_TICKS 后释放 S1/S2，帧计数→5
8  静默回程键释放(DB_STEP_TICKS)→9
9  3 tick 稳定→5
```
trace 标签：`dofgo(total,K) dofii dofam dofa dofdr dofsh(n,rem,leg;flg1=用户帧) dofrt doffa dofrn dofrb dofend`。

## 4. 构建与部署

### 构建（Windows，zig 0.17.1）
```
PYTHONUTF8=1 python src/a7r3-native-ui/scripts/build_ui_artifacts.py \
  --fw-root dumps/emu/diagbuild/fwroot --out-dir build/<名字> \
  --zig tools/zig/zig-x86_64-windows-0.17.1/zig.exe \
  --define A7_LUT_MENU --define LB_RESIDENT --define LB_WATCH --define A7_DOF_BRACKET
```
硬性检查：`DT_RELCOUNT=0`、无 RWX 段（脚本自动审计）。

### QEMU（WSL）
`bash tools/emu/try_build.sh <名字> build/<名字> TEST` —— 4/4 PASS 是底线（WSL symlink 已指向 `C:\Codex document\a7r3_fw_v310`）。

### 部署
`python tools/deploy_so.py build/<名字>/liba7r_menu_product_v21.so`（`.new`+`mv`、`57285:1000`、`0755`、ro、sync、重启）。
**已验证铁律**：部署重启相机后，下一次会话建立大概率卡死（limbo）→ **每次部署前让用户拔插一次 USB**。
注意：`deploy_so.py` 的 `sh()` 只检查 OK 标记，**remount ro 可能静默失败**（22:58 实例：`Device or resource busy` 但脚本报 ok）——部署后应 `sh! mount | grep usr` 复核。

### trace
`python tools/svc/pull_trace.py`（最可靠）；文件 >150000B 会截断丢早期行；相机 busybox 无 head/wc，验证文件用 `busybox grep`。

## 5. 证据清单（dumps/s1/）
- `trace_0433.txt`：GetPhyKeyStatus 键线裁决（0x1f4 翻转、0x7fffffff 未注册）
- `trace_0507.txt`：等快门全链路（dofdr→dofsh flg=1→自动帧→dofend why=0）
- 用户文件数验收：各2=5 文件（E/F 版）、各5=11 文件（b92ccc76）；各10/15/20 用户实测稳定
- 速度阶梯（每档均真机验收）：4.4s/帧 → B `b49d1849` → E `f55fdee6`（排队裁决）→ 终档 `b92ccc76`；步幅阶梯 0.2→0.5s `7785773d` → 0.8s `addf8f20` → 1.5s `115683d5` → **2.5s `fcc4d252`（锁定）**

## 6. 已知问题 / 未验证项 / 红线

1. **USB limbo**：部署重启后多次绑定/认证叠加会把相机 USB 打进 limbo（0BFF 在但打不开、0336 不出现、软件拔插找不到节点）。`senser_session` 的自恢复对此无效，**硬件拔插是唯一解**。已加的重试/usb_cycle 保留作兜底。
2. **/usr 待 fsck**：22:58 部署后 /usr 曾带 rw 状态重启（remount ro 静默失败）。下次连机先跑只读检查（`e2fsck -n`），如有脏块按既往流程修复。
3. `dofbracket2` 构建曾导致整机黑屏（2026-12-15 凌晨），**根因始终未确定**（BLE 键已排除；嫌疑为 MF 验证代码/节拍变更）。本最终版不含该嫌疑代码。
4. 步幅 2.5s 在长焦/微距镜头或接近行程端点时可能空转（到位后再按无效果）——属光学极限。
5. MF 辅助放大：FAR/NEAR 步进固有触发，BLE 键路径下放大居中，用户已接受，**不必再修**。
6. 勿回退 UM_CONNECTOR S1/S2（只触发首次）；勿在 fork 子进程里调 im.elf 内部对象；不加常驻 fork。
7. 单变量纪律 & 验收口径：任何速度/步幅改动必须"数回放文件数=预期"才算通过（trace 只数按键不数照片）；参考 `feedback-evidence-only` 记忆。

## 7. 快速验收（接手后第一条命令序列）
```
拔插 USB → python tools/deploy_so.py build/<新构建>  → 用户测各2张 → 回放数 5 文件
```

末尾提醒：相机侧所有操作以用户物理动作（拔插/开关机）为准，绝不主动触碰。
