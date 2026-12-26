# DOF_PRECISION_PLAN — 按键时序独立回放与回程精度方案 (P7)

时间: 2026-12-18T03:32Z (UTC) · 数据源: build/focus-inh/camera-20261218-025842/key-timing.csv, dof-trace.txt, dumps/s1/trace_0507.txt, trace_0433.txt

## 1. "两次时间差 618/579ms" 复核结果 — 未能在现有数据中复现

扫描范围与结论:
- key-timing.csv 全部相邻差 (press→press, rel→rel, rel→press, held 内差): 无 618/579。
- 550–680ms 窗口候选 (key-timing 全对差): 576, 577, 579*, 580, 581, 582, 598, 610, 615*, 616, 617, 619, 620, 623, 626, 630, 633 — 均为零散巧合, 无稳定成对结构。
- trace_0507/0433 事件对差 (550–680ms): dofe1↔dofe2、dofe1↔dofe1 等占多数 (键线轮询节奏 ~110/230/340ms 的谐波), 618/579 命中均为调度噪声, 无标签对稳定复现。
- press→dofk 布防沿差: 0ms (12 次按压与 dofk 沿同刻)。
- 结论: 618/579ms 出自旧会话分析, 当前落盘文件不可复现。**如实记录, 不构造近似替代。**

## 2. 已验证的真实时序事实

1. rel(1223.956)→press(1226.157) = **2201ms** (非 2286; 0x2286 是十六进制常量 8838, 见 FOCUS_DRIVER_REPORT.md §2)。
2. 12 次按压方向序列 NEAR×3 → FAR×6 → NEAR×3, held 2690–3173ms — 两次 NEAR 段之间有 FAR 段, 即存在**逆序回程** (NEAR→FAR→NEAR)。
3. dof-trace t386: dofgo 1211.162 → dofend 1267.016 (r3=7), 与 key-timing 会话窗口吻合 (首 press 1215.621 在 dofgo 后 4.5s)。

## 3. 回放方法定义 (单调时钟)

- 时间基准: key-timing.csv 的 press_s/release_s 为会话内单调秒 (monotonic, 非墙钟); 差值一律用同一时钟内两事件相减。
- 禁止: 将按键间隔 (rel→press) 当作镜头位置误差 — 按键节奏由人手/驱动决定, 与光学回程偏差无因果。
- 位置误差只能来自: 同一方向指令两次触发后的**实际焦点位置**读数差 — focus-inh 采样器无法读焦点位置 (README), 需 fx 系列模拟跑 + dof 事件序列推断。

## 4. 逆序回程分析 (模拟侧, 供 P4–6 用)

- product.c case8: dofrb 回程与去程同按住时长; db_finish 出 dofend; db_t>=6000 强制 finish(10)。
- 方案: 每轮 NEAR/FAR 各 N 次, 记录 dofrt/doffa/dofrn (去程) 与 dofrb (回程) 步进数及 dofe1/2 抖动; 回程偏差 = |去程步进 − 回程步进| 及两次回程间步进差的极差, 写入 DOF_RETURN_ERROR.csv。
- 偏差判定不含按键时差; 按键时差仅作为"驱动节奏"附注列。

## 5. 遗留
- 618/579ms 原始出处不可考 (旧会话未落盘), 标记为未解决; 若后续在旧 trace 中找到出处再回填。
