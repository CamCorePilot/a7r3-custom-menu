# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3p. 第十六轮（2026-12-09 03:24）—— **触控运行时已成功常驻并装上钩子**

### 真正的两个门（都在 gate 里，跟清单校验无关）
1. owner 的 `touch_owner_gate()`：要求 `audio.phase==LP_ACTIVE` → 放宽为"WAKING 且无 error 也接受"；
2. **触控运行时自己的 `power_gate.c: pg_check()`** 也从 owner 的 8KiB 帧里再查一遍
   `PG_W_AUDIO_PHASE(45)==0 && !(PG_W_AUDIO_CONTROL(48)&3)` → 同样放宽（新增 `PG_W_AUDIO_ERROR 47`）。
   之前"准备阶段跑几千步还不停"就是卡在 `as_admit()` 返回 0 在空转等 admission，不是哈希慢；加预算当然没用。

### 实测（冷启动后）
```
audio.phase=3(LP_WAKING) word=0x5 error=0   menu LP_ACTIVE   owner phase=22 ready=1
tl: attempted=1 entered=1  preparing 计数 1..697 然后 entry_result=0x0
    stage=5 (TL_ENTRY_RETURNED)  known_core=1
/proc/<im>/maps: a7r_touch = 7 段
```
准备阶段总步数 ≈ **698**（理论值：owner 2 + core 4 + viewUnified4 57 + viewUnified2 219 + libObj 397 ≈ 679，加 mp/v3 几十块，吻合）。
`known_core=1` 说明运行时会记录已验证身份，后续启动走快路径（不必再跑 2 分钟）。

### 装机（本轮结束）
- `/usr/lib/liba7r_startup_full_v14.so` = 重建版 `b5f3db91…`（放宽 gate + 预算 16384）；
- `/usr/lib/liba7r_touch_full_runtime_v7.so` = 重建版 `68f3fce6…`（163,700 B，放宽 `pg_check` 音频条件）；
- `/usr/lib/a7r_touch_boot_v1.bin` = 按上述 owner+core 重新封印 `4e96c655…`；
- `/usr/lib/liba7r_startup_full_v14.so.orig` = 原厂 owner（回滚用，`fc1f5b19…`）；
- 菜单模块 = `build/ui-owner2`。

### 下一步
1. 验证触摸是否真的作用到 UI：让用户轻触原厂菜单（或走 `libproF9` 的 F910 op7/op8 合成触摸）；
2. `ffc_runtime_bridge`：让 View 0xFFC（我们的页面）接受触摸/按键；
3. v7 主菜单（左轨 7 项 + 12 格）做成该 View 内容 + 设置持久化；
4. 验收：MENU 出 v7、可操作、冷启动保持、回滚可用。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated: touch runtime resident')
