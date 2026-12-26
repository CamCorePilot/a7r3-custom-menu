# 测试与技术报告

各报告对应当时的固件和实验配置。模拟器结果只反映虚拟硬件行为。当前操作方法见[使用手册](../USER_GUIDE.md)。

## 景深包围与对焦

- [景深首帧与长曝光时间复核](CENTER_AND_CLOCK_QEMU_2026-12-24.md)
- [A7R III 五张景深包围离线核验（2026-12-24）](DOF_FOCUS_QEMU_2026-12-24.md)
- [ILCE-7RM3 QEMU 镜头双向对焦与五张景深包围闭环报告（2026-12-25）](DOF_FOCUS_QEMU_2026-12-25.md)
- [景深包围原厂直驱与真机实测（2026-12-20）](DOF_REAL_CAMERA.md)
- [FOCUS_1D_DIVERGENCE — 0x1D 有无差异调查（持续更新）](FOCUS_1D_DIVERGENCE.md)
- [FOCUS_DRIVER_REPORT — fx203/fx204 焦点驱动追迹 (P3)](FOCUS_DRIVER_REPORT.md)
- [FOCUS_NEAR_FAR_HOLD — NEAR/FAR 独立对焦键按住实验报告（fx226）](FOCUS_NEAR_FAR_HOLD.md)
- [REAL_VS_QEMU — 真机采样 vs QEMU 模拟对照 (P2)](REAL_VS_QEMU.md)

## 长曝光与 RAW

- [长曝 14 位候选 2 与 DOF 文件名修复（2026-12-22）](BULB14_CAND2_CHECK.md)
- [B 门 14 位 RAW：v7 菜单第 37 项离线实现记录（2026-12-22）](BULB14_OFFLINE_IMPLEMENTATION_2026-12-22.md)
- [ILCE-7RM3 长曝光与景深互斥测试（2026-12-24）](BULB_LONG_STRESS_2026-12-24.md)
- [ILCE-7RM3 定时 B 门、释放和 RAW 写卡复核](BULB_QEMU_FIXES_2026-12-24.md)
- [RAW14_ANALYSIS.md — 离线 ARW 分析器（阶段 analyzer，2026-12-20）](RAW14_ANALYSIS.md)
- [A7R III FW 3.10｜B 门 14 位 RAW 社区方案复核](RAW14_COMMUNITY_REVIEW_2026-12-20.md)
- [RAW14_RESEARCH.md — 长曝14位RAW 只读研究（阶段 raw，2026-12-20）](RAW14_RESEARCH.md)

## 菜单、LUT 与版本记录

- [「硬件LUT色彩」接通评估（2026-12-11，只评估，没动代码、没碰相机）](LUT_EVAL.md)
- [A7R III FW 3.10｜dof-swh-v8-w5g 离线审查](REVIEW_V8_W5G_AUDIO.md)
- [V8.1 变更日志（dof-swh-v8.1）](V8_1_CHANGELOG.md)
- [v8.1-fix1 离线复核 · ILCE-7RM3 FW 3.10](V8_1_FIX1_REVIEW.md)
- [V8.1 测试报告（dof-swh-v8.1）](V8_1_TEST_REPORT.md)
