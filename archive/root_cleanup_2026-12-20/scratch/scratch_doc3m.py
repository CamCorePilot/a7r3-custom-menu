# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3m. 第十三轮（2026-12-09 02:06）—— 触控不放行的真因：**audio 电源相位卡在 LP_WAKING**

### 读判决的通道（已打通，以后直接用）
`libproBF.so`（已装机）+ Senser `commandBF10`：64B 请求 = `"A7SFQ014"` + u32(1) + u32(**im.elf 的 pid**) + 48B 零；
回 8192B 整帧（owner 的 `owner_report_cache`）。**必须先给 `tools/svc/senser_session.py` 的命令组白名单加 `0xBF`**（已加，原来只有 0xA7/0xFA/0xBC）。
帧内布局：`out[2]=build, out[3]=phase, out[4]=error, out[8]=ready`；`out+16` 是 `lo_status`（`abi,bytes,build,event,generation,error,...`）；
`audio(lp_status)` 在 word 42（`phase=45, error=47, word=48`）；`menu(mp_power_report)` 在 word 66，`menu.control` 在 word 79（`phase=82, word=85`）；
**`tl_report`（触控加载器）在 word 1952，stage 在 1955、attempted 在 1954**。

### 实测判决（本轮真机读数）
```
owner: phase=22  error=0  ready=1  build=0x3110f20e   bootstrap accepted=15  bootstrap_state=3  event=1(INIT)  generation=0
tl_report: abi=1 bytes=108 attempted=0 stage=0(TL_IDLE)      ← 说明 tl_step 已跑，但 eligible() 就没过
audio(lp_status): abi=1 phase=3(LP_WAKING)  epoch=1  error=0  word=0x5
menu(mp_power_report): phase 子项 control.phase=0(LP_ACTIVE)  control.word=0x4  error=0
```
对照 `touch_owner_gate()` 的条件，**唯一不满足的是 audio**：
```
s->audio.phase==LP_ACTIVE(0)   → 实测 3（LP_WAKING）   ✗
(s->audio.word & 3)==0         → 实测 0x5 & 3 = 1      ✗
menu.control.phase==LP_ACTIVE  → 0 ✓ ；menu word&3=0 ✓ ；其余 phase/ready/state/request 全部 ✓
```
也就是说：**触控运行时不是被清单校验挡住的，是被 audio 电源生命周期挡住的**（gate 先于 manifest 校验；`attempted=0` 证明根本没进校验）。

### 这个 audio 卡住是旧账
第二轮起就一直看到 `AP_STARTING/stage=5`、`supervisor.error=15`、`mat_power_observe error 89`，
当时在**菜单侧**打了"空音频可接受"的补丁绕过（不然菜单进不了 RESIDENT）。现在它成了触控加载的硬门。
即 audio provider 的 `lp_*` 相位机在开机后停在 `LP_WAKING`（gate word 低位=1 表示 pause 已授予但没 commit 回来）。

### 下一步（顺序已排好）
1. 在 audio provider 侧（`src/a7r3-custom-shutter/capture-audio-owner/`）查为什么 `lp_resume` 没把相位从 LP_WAKING 推到 LP_ACTIVE；
   对照 owner 的 `lo_bootstrap_arm`/`lo_event(INIT)` 流程与 `ap_power_api` 的 pause/resume 调用序列；
2. 修好后先离线跑该工程的测试，再冷启动验证：`BF10` 里 `audio.phase==0 && (audio.word&3)==0`；
3. 然后 `tl_report.attempted` 应变成 ≥1、`stage` 进入 11(VERIFYING)/5(ENTRY_RETURNED)，`/proc/<im>/maps` 应出现 `a7r_touch`；
4. 触控加载后用 `ffc_runtime_bridge` 验证 View 0xFFC 的触摸。

### 当前装机（本轮结束）
- 菜单模块换成带"owner 报告读取"诊断的构建（`build/ui-owner2`，68940 B，sha256 `5b2c3a1c…`），其余行为不变（start() 里仍一次性接管 MENU）；
- `/usr/lib` 里触控三件套仍在（未加载，惰性）；
- 相机普通 USB、`/usr` ro、原厂菜单正常。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-13 notes')
