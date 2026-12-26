# FOCUS_DRIVER_REPORT — fx203/fx204 焦点驱动追迹 (P3)

时间: 2026-12-18T03:28Z (UTC) · 数据源: ~/emu/run-fx203/run.out, run-fx204/run.out, fx203/204_driver.log, review_20261216/watch*.c, bus19.c · 插件: watch32.so (两跑相同)

## 1. 钩子命中统计 (EX 行计数)

| tag | fx203 | fx204 | 说明 |
|---|---|---|---|
| WRAP | 3294 | 3326 | 键线/包装钩子 0x63dc92c |
| RME_V / MED_V | 710 / 710 | 683 / 683 | 成对出现 (watch10 钩子) |
| CAN | 100 | — | 0x700 入口 |
| SEND | 59 | 58 | bl 0x438fe8 调用点 (watch23–27 双钩子 0x4d0/0xfe8) |
| LIRO | 29 | 30 | 0xa90 镜头 ROM 函数 af00b5f8 |
| INHCTOR/INHCHG/INHUPD/INHUPDINH | 51/57/45/67 | 51/59/48/69 | focus-inh 相关内部函数 |
| SWH_V/L43 系列 | 29×6 组 | 30×6 组 | L43 调用链完整闭环 (OK162/OK2/ZERO/EXIT 各 29) |

两跑结构一致 (SEND 59 vs 58, LIRO 29 vs 30, L43 链 29 vs 30): 重复性良好。

## 2. "0x08 r[10]=1 得 2286" 的更正

- 实际命中: `EX WRAP 63dc92c t r1=0000c06a r2=00002286 r3=00000001` (fx203 run.out 行 154816, t≈39.7s; 行 210090, t≈72.8s)。
- **0x2286 是十六进制 = 8838 (十进制)**, 不是 2286ms。旧会话 "与 rel1→press2 间隔 2286ms 精确吻合" 的说法**不成立**:
  - key-timing.csv 实际 rel(1223.956)→press(1226.157) = **2201ms**。
  - 两者无对应关系; 0x2286 与 focus-inh 的 c06a_inferred="0x2286" 同源 (README: 仅推断字段, 无直接读取)。
- 结论: 0xc06a 寄存器查询返回 0x2286 是镜头/固件内部常量 (与 factor_2622 状态位相关), **不得**解读为按键时间量。

## 3. SEND=0 与 LIRO 下游

- 59 次 SEND 钩子命中时 r0=0x09594888 (入参指针, 非返回值); watch23–27 的 I_PRE/I_RET 钩子用于捕获返回值 0 — 即 SEND 返回 0 的 59 次观测与 LIRO 命中同会话发生。
- LIRO 下游序列 (fx203 首例, t=121869ms):
  `EX LIRO (lr=063bc2d9) → +21ms EX RME_V (0x11f414d0) → 同 ms EX MED_V (0x12000838) → +99ms 恢复 WRAP 键线轮询`。
  RME_V/MED_V 是 watch10 表内成对钩子 (va 0x4d0/0x838), LIRO 后跟随的是**电压/中位查询类只读指令**, 不是写路径。
- LIRO 语义: bus19.c 注释 `0xa90,af00b5f8,LIRO … Read-only`; serial.log 中 `LIRO (liro) rev:4-MUSASHI` 为镜头 ROM 版本行。LIRO = 镜头 ROM 只读状态函数。
- **无 1D**: watch 系列钩子表 (watch10–27, bus19) 中不存在 1D 标签; fx203/204 run.out 亦无 0x1d 命中。SEND 路径不经 1D 指令, 走的是 bl 0x438fe8 + LIRO 只读查询分支。

## 4. 按压时序 (fx203_driver.log)
- 14 次 repress, last_ms 116107→173028, 间隔序列 8956,3101,5102,3863,4015,4011,3927,4483,4384,3398,3694,3896,4091ms — 与真机 held 2690–3173ms 不同源 (模拟器按键驱动节奏), 仅供对照。

## 5. 结论
1. 焦点驱动的抑制路径在 QEMU 侧表现为 INH* 四函数 + SEND(返回0) + LIRO 只读查询, 无写指令、无 1D。
2. 0x2286 为十六进制常量, 旧 "2286ms 吻合" 结论作废 (见 §2)。
3. LIRO 下游 = RME_V/MED_V 只读查询 + WRAP 轮询恢复; 未发现其他写指令路径。
4. 遗留: SEND 返回值 0 的语义 (失败 vs 无操作) 需对照 0x438fe8 反汇编确认, 本任务约束内不展开。
