# 长曝 14 位候选 2 与 DOF 文件名修复（2026-12-22）

仅离线。候选库 build/bulb14-cand2/liba7r_menu_product_v21.so，SHA256 3DB97D308D3A5BD7923838E4A45EC5BEEF31F5FB56A23788F20B1E00BDF89691。沿用 v8 构建参数加 A7_BULB14，不含启动写入自检，不含 DOF 改名实验。未部署。

- bulb14.c 对开和关分别校验初始窗口。写入失败时从本次尝试的半字开始逆序还原，包括可能的短写。回滚写入失败或无法完整确认原状态返回 B14_EROLLBACK (-4)。不识别的初始窗口拒写。六次写入仍非原子，不保证并发执行或断电安全。
- product.c 对菜单索引做范围检查，启动、重新开页、切换后按实际回读显示。无法确定时使用现有横线，b14s 依次记录请求、返回码和回读。索引 0x25。
- build/bulb14-menu2/tests.log 为全套 UI 测试。test_bulb14.c 包括双向六处短写、验证读失败、回滚报错、静默丢写、回滚读失败、混合窗口拒写。build/bulb14-menu2/serial.log 是测试宏调用 v7_write_opt 的日志，跳过绘制。
- 独立目录 ../a7r3-dof-filename-lab 的 experimental 下修复 Adobe RGB 文件名。只对文件名剥离一个前导下划线，前缀配置仍拒绝下划线开头。原有菜单用例 m03 增加正反例。见 acceptance/menu2.log。真实写卡仍待验证。
- UI 仿真用 make_list_variant.py 创建单独源码副本，rail 1、group 2，初始 a7_top 改为 11，除此之外与候选相同，不带自检。仿真配方 ilce_7m3，使用本项目固件输入。打开页面后先核对选中项，再运行 tools/emu/test_bulb14_menu.py b14list2 --toggle。
- 尚未证明目标指令缓存生效、实际曝光位深或真机稳定性。需实拍 ARW 对照。
实际 UI 测试通过。build/bulb14-b14list2/ 下 before.png、on.png、off.png 依次显示关、开、关。serial.log 第 3047、3082 行 b14s 请求/返回码/回读分别为 1/0/1 和 0/0/0。
