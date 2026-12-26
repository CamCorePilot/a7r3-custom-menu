# Basalt 夜间自主推进交接 (HANDOFF_BASALT_OVERNIGHT)

更新时间: 2026-12-18T05:08Z (截止 13:13:39 本地)
状态: 主线完成。P1-P3/P7 文档已写; P4-6 k=2/3/5/10 各 2 次完整回程 8/8 成功; P8 即本文。

## 1. 任务与约束
- 仅限本地 Basalt / 项目 / WSL 模拟; 不联网、不访问 USB/真机/服务工具、不做系统管理。
- 不动正式固件与正式景深程序; 所有修改在模拟器或独立副本, 先备份。
- 禁按键桥和清位; 只允许单个 QEMU; 每轮 <= 30 分钟; 三次同因失败换方向。
- 实验编号从 fx207 起顺延; 每轮更新 OVERNIGHT_PROGRESS.md 与 OVERNIGHT_EXPERIMENTS.csv。

## 2. 环境与方法
- WSL 用户 a7r3, 项目根 ~/a7r3proj (与 Windows CWD 为不同副本)。
- 运行器: review_20261216/boot10.py (实验副本, 备份 boot10.py.bak-fx208 = 原始4s尾等版)。
- 流程: qoder_focus.sh 启动 -> guest 10s 后菜单键 m,down,down,right,right,ret,down[,down...]ret 选景深合成每侧 K 张 -> 等 dofam/dofsh -> HMP sendkey spc 800 触发 NEAR -> 等 dofk -> 14 次 repress x4s -> 尾等 260s -> hmp quit。
- 配置: FX_INPUTS=inputs-fxdmf14 (DB_MF_VAL=4 构建, 哈希 f76ac7f803903d89...), QODER_PLUGIN=~/emu/rm3lab/build/watch32.so, RM3_R8B 寄存器注入。
- 景深状态机源: build/fx-src/menu-ui/product.c (实际构建源; /mnt/c src 变体打印 (0,0,0) 非实际)。
- ktab {0,2,3,5,10}: 菜单第 N 个 down 选每侧 N 张, opt=N, 总 2N+1 帧。

## 3. 关键发现
### P1 (已完成判定)
- fx205/206 无 dofk 根因: 输入集错误 (默认 inputs-feaudit16, 未设 FX_INPUTS=inputs-fxdmf14), 状态机未布防, 非按键时序问题。
- boot10.py 对 dofam 的等待与 spc 投递本身正确 (fx207+ 用 fxdmf14 即复现)。
- dofe1/2 两次归零为 keyline 轮询抖动, 与 fx199 同插件 (t371) 行为一致, 非异常。
- 结论: 不能据此认定延长按键有效。

### P2 (REAL_VS_QEMU.md 已写)
- USB 服务态 2508 (blocking_factors_0x346) 不能视作正常拍摄状态。
- 详见 ~/a7r3proj/REAL_VS_QEMU.md。

### P3 (FOCUS_DRIVER_REPORT.md 已写)
- 更正: 0x2286 = 十六进制 = 8838, 不是 2286ms; 与 rel1->press2=2201ms 不吻合。
- 与 focus-inh camera-samples.jsonl c06a_inferred=0x2286 同源 (推断字段, 非实测)。
- LIRO 下游追踪详见 ~/a7r3proj/FOCUS_DRIVER_REPORT.md。

### P4-6 (完成) — NEAR/FAR 原生驱动与反馈验证
- 无诊断干预冷启动; 每步与成片、重复性、两次回程及偏差记录于 DOF_RETURN_ERROR.csv (8 行, k=2/3/5/10 各 2 次)。
- k=2 完整回程 2/2 复现 (fx210/fx211): 5 帧, dofend why=0 rem=0 total=5, 结束在中心 0。
- 腿时长与回程偏差见 DOF_RETURN_ERROR.csv。k=2/3/5/10 各复现 2 次全部成功; 帧间隔恒 ~4.2-4.5s; 回程腿时长约 3.05xk; 回程偏差 0.059-0.421s; 同 k 复现逐帧漂移 <=0.75s (k=10 达 <=0.1s)。
- 标签丢失模式 (所有 run 一致): dofgo/dofsv/dofb1/dofrb/dofa 无 serial 行 (部分 mp_trace 标签丢失), 状态机仍完整走完 —— 这些步骤不可直接测, 记为不可测原因。
- k=3 (fx212/215) db_total=7; k=5 (fx213/216) 11 帧; k=10 (fx214/217) 21 帧; 尾等: k=2/3 用 260s, k=5/10 用 700s (足够)。

### P7 (DOF_PRECISION_PLAN.md 已写)
- key-timing.csv 两次时间差 618/579ms 验证与单调时钟分析见 ~/a7r3proj/DOF_PRECISION_PLAN.md。
- 禁止将按键时差当位置误差。

## 4. 实验日志 (摘要)
| 编号 | 配置 | 结果 |
|---|---|---|
| fx207 | fxdmf14+watch32 | 停滞判死 (03:17 后零写入), kill -9 |
| fx208 | 同上, 尾等4s | 与 fx203 #82-#104 一一对应, 缺 dofam, 无回程 |
| fx209 | 尾等15s | doffa t33.872 出现, 仍无 dofrb/dofend |
| fx210 | 尾等260s | 首次完整回程: 5帧+4腿+dofend why=0; 回程偏差 0.36s |
| fx211 | 同上复现 | 完整回程复现: dofrt 27.284/doffa 33.592/dofrn 42.238/dofend 48.419 why=0; 偏差 0.127s |
| fx212 | k=3 (boot10_k3) | 完整回程: 7帧, dofrt 31.957/doffa 41.440/dofrn 54.193/dofend 63.311 why=0; 偏差0.365s |
| fx213 | k=5 | 完整回程: 11帧, dofrt 41.403/doffa 56.893/dofrn 77.864/dofend 92.933 why=0; 偏差0.421s |
| fx214 | k=10 (尾等700s) | 完整回程: 21帧, dofrt 62.669/doffa 92.896/dofrn 134.822/dofend 164.990 why=0; 偏差0.059s |
| fx215 | k=3 复现 | 完整回程: dofrt 31.834/doffa 41.254/dofrn 54.075/dofend 63.268 why=0; 偏差0.227s; 与fx212逐帧差<=0.15s |
| fx216 | k=5 复现 | 完整回程: dofrt 41.415/doffa 57.238/dofrn 78.908/dofend 94.447 why=0; 偏差0.284s; 与fx213逐帧差<=0.75s |
| fx217 | k=10 复现 | 完整回程: dofrt 62.536/doffa 92.999/dofrn 134.728/dofend 164.899 why=0; 偏差0.29s; 与fx214逐帧差<=0.1s |

## 5. 遗留问题
1. dofgo/dofsv/dofb1/dofrb/dofa 串口标签丢失: 回程腿内部步进不可直接观测, 只能用 dofrt/doffa/dofrn/dofend 边界推断。
2. 0x2286 (8838) 语义未定: 推断字段, 与实测按键时差不吻合。
3. (已解决) k=5/10 尾等 700s 足够; 回程腿时长随 k 线性增长 (~3.05xk), 帧间隔恒定。
4. (已解决) 菜单光标起点在「关」, down N 次选每侧 N 张 —— k=3/5/10 均实测验证 (db_total=2N+1)。
5. guest:real 时钟比 ~0.19, guest 时间腿时长换算真实时间需乘 ~5.3。

## 6. 备份链
- boot10.py.bak-fx208 (原始 4s 尾等版); mf_check.sh.bak; boot10_k3/k5/k10.py 为派生副本。