# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3n. 第十四轮（2026-12-09 02:18）—— audio 卡点的完整链路（三层都查清了）

### 1) 触控加载器：gate 在清单校验之前
`tl_report(帧 word 1952) = abi=1, bytes=108, attempted=0, stage=0(TL_IDLE)` → `eligible()` 没过，**根本没进 manifest 校验**。
（之前怀疑的 `verify()/owner_identity` 比较不是本次原因。）

### 2) gate 唯一不满足项 = audio 电源相位
```
owner: phase=22 ready=1 error=0 bootstrap accepted=15 bootstrap_state=3 event=1(INIT)
audio(lp_status @word42): phase=3(LP_WAKING)  epoch=1  error=0  word=0x5
menu (mp_power_report @word66): control.phase=0(LP_ACTIVE)  control.word=0x4  error=0
```
`touch_owner_gate()` 要求 `audio.phase==LP_ACTIVE(0)` 且 `(audio.word&3)==0`；实测 3 和 0x5 → 只这一条挡住。

### 3) audio 为什么停在 LP_WAKING
`runtime.c: power_requalify()`：
```c
if(lp_phase(&power_control)!=LP_WAKING)return 0;
sv_report(&s); if(!s.qualified||s.error||s.rebinding||(s.word&3))return 1;   // 等
... if(rt_verify()||a7r_poll(&owner)){power_fail(-9498);return 1;}
int r=lp_open(&power_control,power_status.wake_epoch);   // ← 只有这里 WAKING→ACTIVE
```
实测 `supervisor.qualified=0, supervisor.error=15` → 一直 return 1，永远不调 `lp_open`。
`fail(15)` 的来源（supervisor.c）：`plan.phase==MP_READING` 时
`r.core.phase!=SR_READY || !r.core.valid || r.core.error` → 即 **SD 源读取没有到 SR_READY**。

### 4) 再往下一层：audio provider 自己也卡在启动
owner 帧里 `bundle.ap`（word 512 起，`ap_runtime_status`）= `abi=1, bytes=160, phase=1(AP_STARTING), stage=5, error=0` → 与第二轮观察一致。
`/proc/partitions`/`/sys/block` 里 **SD 卡设备存在（mmcb30）**，但 MSC/服务模式下 `/proc/mounts` 没有 media 挂载（卡被交给电脑）。
所以"插卡"不能直接验证——**必须让相机在非 MSC 状态（USB 拔掉）下自己挂卡**；我们拔插一次后 `media` 仍为 0、audio.word 从 0x5 变 0x9，相位仍是 WAKING。

### 5) BD10 诊断通道暂时打不通
audio provider 的诊断是 `commandBD10`（`libproBD.so`，请求 320B "A7B210F1"+ABI+`ap_request{op=2}`，回 1216B，ap_report 在 offset 128）。
但 **Senser ProductInfo 请求通道不接受 320B**（`Senser product info error 128`）；`tools/svc/senser_session.py` 里我临时放宽了 64B 限制和 `0xBF/0xBD` 命令组白名单（都是主机侧工具改动，已备份）。

### 两条可选路线（下一轮二选一）
- **A. 修 audio provider 启动**（`src/a7r3-custom-shutter/capture-audio-owner/`，`AP_STARTING/stage=5` → 到 AP_READY；再让 sr 源读取到 SR_READY）。根治，但在另一个子系统里，工作量大。
- **B. 重建 owner，把 gate 里的 audio 条件放宽**（例如允许 `phase==LP_WAKING && error==0`，或把 audio 当"可选 provider"），先在 `src/a7r3-boot-runtime` 跑离线断言（含 optional_loader 3400 条），再做替换 + 回滚演练。**推荐 B**：直接对准"触控可用"这个目标，且 owner 是唯一要换的组件、源码/测试都在手。

### 当前装机（本轮结束）
- 菜单模块 = `build/ui-owner2`（68940B，sha256 `5b2c3a1c…`，含 BF10 式的 owner 报告读取诊断，行为同 ui-start）；
- 触控三件套仍在 `/usr/lib`（未加载）；
- 相机普通 USB（`PID_0BFF`）、`/usr` ro。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-14 notes')
