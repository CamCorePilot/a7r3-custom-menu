# V8.1 变更日志（dof-swh-v8.1）

日期：2026-12-20 ｜ 阶段：build ｜ 状态：离线构建完成，未部署、未真机验证

## 基线
- 源码：src/a7r3-native-ui（含前4阶段 audio/wifi/persist/menu 全部实现）
- 构建参数（HANDOFF_CODEX_2026-12-20.md v8 参数）：A7_LUT_MENU、LB_RESIDENT、LB_WATCH、A7_DOF_SWH、DS_ARG1=4、DS_REPS=1u、DS_WAIT2_TICKS=0u、DS_S1_TICKS=1u、A7_WIFI5G（DS_WALL_TICKS 用源码默认 6u，与 v7 定稿一致）
- 输出目录：build/dof-swh-v8.1（新目录，未覆盖 v7/v4/v8-w5g）

## 本次修复（前4阶段遗漏）
1. scripts/build_ui_artifacts.py：mp_sources 补入 wifi5g_persist.c。此前 persist 阶段只加了源文件与测试，未加入构建清单，链接时报 w5gp_save/w5gp_load 未定义。
2. menu-ui/wifi5g_persist.c：去掉 #include <string.h>（zig arm-linux-gnueabi 目标无 libc 头，已实测确认），改为文件内静态 w5gp_strlen/w5gp_memcpy。行为语义不变，宿主机测试 test_wifi5g_persist 全部通过。

## 产物（build/dof-swh-v8.1）
| 文件 | 字节 | SHA256 |
| --- | --- | --- |
| liba7r_menu_product_v21.so | 168528 | 15005cf0284cb637f9ad3626b57dc332546e44f260e148a537c10debe75c8475 |
| scene-current.elf | 62432 | 5065591cba822c634f405ecd80ae6ba17c70ac92125badf762c416634d70f377 |
| libproBC.so | 3480 | a30cf1b3267274ded4ba3ddf3b879e0d1fc8c3823c4988c01ab87d0295e58b9c |
| libproFA.so | 45776 | 12c44eb3772a08ee2cf90bc7f485e2cf94e5edee409294f4f75e590d9d877ab9 |

主 .so SHA1：c095987f1050223eba24826d9e05bca6f92e91fe

## 未变更
- 定稿对照 build/dof-swh-v7（SHA1 0a8c7a76541cdfc7d7b5799967c66f8eb52b498a，160392 B）复核未被触碰。
- 未刷写任何目录，未连接相机。
