# V8.1 测试报告（dof-swh-v8.1）

日期：2026-12-20 ｜ 阶段：build ｜ 环境：WSL 离线（gcc / zig 0.17.1），未连接相机、未部署、无真机数据

## 1. 回归测试（修复后全量重跑）— 全部通过
命令：`CC=gcc python3 tests/run_all_tests.py`（src/a7r3-native-ui）
- [PASS] test_audio_transaction：1714 断言
- [PASS] test_audio_menu：58 断言
- [PASS] test_page：3731 断言（空槽禁播/返回后音频完成/暂停输入关闭）
- [PASS] test_map_reader：77 断言
- [PASS] test_control：35 检查（forbidden_start_remove_drain/noload_only/nonce_bound）
- [PASS] test_menu_snapshot：8 断言
- [PASS] test_wifi5g：missing/bad_sig/bad_prot/install/ch149/ch36/auto/bounds/bad_orig/self_ref/reload/base_swap/rollback/fallback
- [PASS] test_wifi5g_persist：3 选项往返、3 参数校验、6 失败路径、读回校验、4 加载用例
独立菜单表：`gcc -std=c11 -O1 -g -Imenu-ui menu-ui/v7_menu_data.c tests/test_v7_menu_data.c` → 5 cats / 26 groups / 208 items（123 enum、78 action、7 EXT）/ 605 options / 9 quick。

## 2. 本次修复的两处遗漏（前4阶段）
1. build_ui_artifacts.py 源清单缺 wifi5g_persist.c → 链接报 w5gp_save/w5gp_load 未定义；已补入 mp_sources。
2. wifi5g_persist.c 依赖 <string.h>（zig arm 目标无 libc 头，实测 fatal error）→ 改本地静态 w5gp_strlen/w5gp_memcpy；test_wifi5g_persist 仍全过，语义不变。

## 3. 独立构建（build/dof-swh-v8.1）
参数：A7_LUT_MENU、LB_RESIDENT、LB_WATCH、A7_DOF_SWH、DS_ARG1=4、DS_REPS=1u、DS_WAIT2_TICKS=0u、DS_S1_TICKS=1u、A7_WIFI5G。DS_WALL_TICKS 用源码默认 6u（HANDOFF 未显式传，与 v7 定稿一致）。
产物 4 个（见 V8_1_CHANGELOG.md 哈希表）。主 .so 168528 B。

## 4. ELF 依赖 / 导入 / 导出（readelf 实测）
- NEEDED：libdl.so.2、libpthread.so.0、libc.so.6、libstdc++.so.6、libgcc_s.so.1（SONAME=liba7r_menu_product_v21.so，BIND_NOW）。
- 导出 4 符号与 version-script 一致：A7ProductViewFactory21、a7r_menu_bootstrap_v21、a7r_menu_power_v21、a7r_menu_product_v21。
- 35 个 UND 导入均为常规 libc/dl/pthread/aeabi/CXXABI/GLIBCXX；无 strlen 残留（wifi5g_persist 已本地化）。

## 5. 菜单 / 景深参数核对
- .so 内 strings 含：音效 1 / 音效 2 / 重新读取音效 / 各2张 / CH36 / CH149 / “设置未保存” / /setting/a7r_wifi5g_opt。
- 景深常量预处理器核对（同 -D）：DS_ARG1=4、DS_REPS=1u、DS_WAIT2_TICKS=0u、DS_S1_TICKS=1u、DS_WALL_TICKS=6u（无 -D 对照为 3/2u/2u/2u/6u），与 v7 定稿一致。

## 6. 结论与限制
- 离线构建与全部静态/宿主回归通过；未通过项：无。
- 限制：以上均为离线/宿主机证据，未做真机验证（未刷写、未连相机、未部署）。景深/菜单/5GHz/音频的真机行为仍需监督程序与实机验收。
- 定稿对照 build/dof-swh-v7（SHA1 0a8c7a76...、160392 B）复核未被触碰；未覆盖任何历史目录。
