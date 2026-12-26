# REAL_VS_QEMU — 真机采样 vs QEMU 模拟对照 (P2)

时间: 2026-12-18T03:25Z (UTC) · 数据源: build/focus-inh/camera-20261218-025842/ · 约束遵守: 全部本地只读分析, 未触真机/USB/服务工具。

## 1. 真机侧证据 (camera-20261218-025842)

### 1.1 抑制因子表 (focus-inh 只读采样, 3 份快照)
- table-0/1/2.json: 三次连续读取**完全一致** — pid=151, start_ticks=108, 4095 词。
- 读取协议 (README): 两次连续一致才接受; 本样本满足。
- camera-samples.jsonl (2026-12-18T02:56:04Z): active_bits=440, factor_2621=0, factor_2622=1, factor_2623=0, c06a_inferred="0x2286" (仅推断, 无直接读取), blocking_factors_0x346=[2508], inhibited_0x346=true。

### 1.2 关键判定: 2508 不是正常拍摄状态
- blocking_factors_0x346 唯一命中 **2508 (0x9CC)**。按既有结论 2508 = USB 服务态因子。
- 含义: 本次真机采样发生在 USB 服务会话下, "焦点被抑制" 的读数不能外推到正常拍摄状态。正常拍摄态的因子表本次**没有**真机数据。
- 因此真机侧只能证明: 服务态下 inhibited=true 且表稳定; 不能证明正常拍摄态抑制与否。

### 1.3 真机时序文件
- key-timing.csv: 12 次按压 (NEAR×3, FAR×6, NEAR×3), press_s 1215.621–1263.812, held 2690–3173ms。
- dof-trace.txt (t386 会话): 1211.162 dofgo → 1267.016 dofend (r3=7), 全程 55.85s; dofe1/dofe2 rc 抖动 (2,0,0xa,0xb…) 与 QEMU 侧 keyline 轮询抖动同类。
- 相邻按压释放→下次按下间隔约 2.0–2.4s (例: rel 1223.956 → press 1226.157 = 2201ms)。

## 2. QEMU 侧证据 (fx203/fx204, compare-fx203-204.json)
- sample_count=59 (两侧各 59 个采样点)。
- real_only 指令 48 个, emu_only 38 个 — 两侧指令轨迹**不重合**。
- mask346_real=[2508]; mask346_emu_any=[] (空) — QEMU 侧从未命中 0x346 掩码, 包括 2508。
- 2508 只出现在 real_only 列表: 与 1.2 一致, 是服务态特有因子, QEMU 无 USB 服务态建模。

## 3. 结论
1. 真机采样时相机处于 USB 服务态 (2508), 该状态读数不代表正常拍摄; 任何 "真机焦点被抑制" 的结论都需重新在正常拍摄态采集。
2. QEMU 侧无 2508, 指令轨迹与真机差异大 (48 vs 38 单边指令), 两侧只能做结构性对照 (因子位、钩子命中), 不能做逐指令等价断言。
3. 表本身在真机侧稳定 (3 次一致), QEMU 侧INH* 钩子 (INHCTOR/INHCHG/INHUPD/INHUPDINH) 计数见 FOCUS_DRIVER_REPORT.md。

## 4. 缺口
- 缺正常拍摄态 (非 USB 服务) 的真机因子表 — 受本任务约束 (禁真机/USB) 无法采集, 记为遗留。
