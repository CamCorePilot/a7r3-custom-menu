# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3o. 第十五轮（2026-12-09 03:06）—— **触控运行时已被加载**；只剩"准备阶段哈希预算"的调优

### 做了什么
1. 用工作区源码**重建 owner**：基线构建与装机件**逐字节一致**（`fc1f5b19…`，79,208 B）——说明工作区源码就是装机固件；
2. 改 `touch_owner_gate.c`：把 audio 条件放宽为"`LP_ACTIVE` 且 word&3==0 **或** `LP_WAKING` 且无 error 且 word&3==1"（注释写明原因：快门音子系统独立缺陷，触控运行时不用音频设备；menu 仍必须 ACTIVE）；
3. 改 `optional_loader.h`：`TL_MAX_PREPARING_RESULTS 2048 → 6144`；
4. 重新封印 128B 清单（绑定新 owner 摘要），与触控 .so 一起装机；
5. 离线测试：`test_optional_loader` 用 zig 编译跑通 **35,340 断言 / 0 失败**（本机没有 clang/make，用 `zig cc -target x86_64-windows-gnu` 替代）。

### 实测结果（真机）
```
owner phase=22 ready=1  audio.phase=3(LP_WAKING) word=0x5  menu ACTIVE   ← 放宽后的 gate 通过
tl: attempted=1  entered=1  entry=0x7003(TL_ENTRY_PREPARING)  stage=8(PREPARING)  preparing=…→2048→cancel
/proc/<im>/maps: a7r_touch = 7 段（加载成功！）
```
即：**gate 通过 → 清单校验通过 → dlopen 成功 → `A7R_Touch_Autostart` 已进入**，然后进入它自己的"分块哈希准备"阶段。
准备阶段在 2048 次时耗尽被取消；提到 6144 后仍然不够（6144 次耗尽，`stage=9`，运行时卸载）。

### 关键量化
- 准备步进速率实测 **≈5.4–6.2 次/秒**（与是否轮询无关；安静 5 分钟也只走 ~1860 步），即 owner 的 worker 循环周期实际 ≈165 ms；
- 因此 2048 次 ≈ 6 分钟、6144 次 ≈ 17 分钟、16384 次 ≈ 45 分钟；
- 触控运行时准备阶段哈希的是原厂库（`file[]` 5 个：power core、触控 core、viewUnified4、…）+ `viewUnified3.so` 的 5 个候选摘要 + 我们的菜单模块（`BF_DYNAMIC_ELF`），总量 >288 MB 的读取当量仍未跑完，说明每步读取的块比 48 KiB 小（`AS_HASH_CHUNK` 需再确认）。

### 下一轮的两条
- **A（最省事）**：把 `TL_MAX_PREPARING_RESULTS` 直接提到 **16384**，冷启动后让它自己跑 ~45 分钟（期间不要进服务模式/不要轮询），然后查 `maps` 与 `tl.stage`；成功后触控就常驻，`ffc_runtime_bridge` 即可接管 View 0xFFC。
- **B（更根治）**：查清 `AS_HASH_CHUNK` 与实际哈希文件总量，或直接用 `libproF9.so`（F910，op1/op3/op12）宿主驱动安装路径装 hook（绕过 autoload 的慢速预算），再决定是否保留 autoload。

### 当前装机（本轮结束，稳定）
- `/usr/lib/liba7r_startup_full_v14.so` = 我们重建的放宽版（`af4dd244…`，79,256 B，含 6144 预算）；
- `/usr/lib/a7r_touch_boot_v1.bin` = 针对该 owner 重新封印的 128B 清单（`fa801487…`）；
- `/usr/lib/liba7r_touch_full_runtime_v7.so` = 163,636 B（`0609b7af…`）；
- 菜单模块 = `build/ui-owner2`；回滚件：`build/owner-base/liba7r_startup_full_v14.so`（=原厂装机件 `fc1f5b19…`）+ `/usr/lib/libIMDB.a7r-factory.so`。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-15 notes')
