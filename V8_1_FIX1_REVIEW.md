# v8.1-fix1 离线复核 · ILCE-7RM3 FW 3.10

基于 dof-swh-v8.1 的 Wi-Fi 解析修复。候选文件 build/dof-swh-v8.1-fix1/liba7r_menu_product_v21.so，169584 B，SHA256 418e8f6a2c4127f381db71187f1b181c3a9ca8ed6a08fb79fce5ed56859fad3b。未部署。

- 旧版在模拟 dlsym 失败且 GOT 保留 0x46ca0 时，新增拒装断言失败。现移除直接使用 GOT 原值的回退。产品路径用 dladdr 校验 libbackup.so 名称及该固件 Thumb 符号相对地址，Backup_read 为 0x1205，Backup_write 为 0x1359。未解析或来源不匹配时首次安装在修改内存权限与槽之前退出。增加 SetGOBand 指纹。
- 先发布原函数，再写入跳转槽，全部校验成功才启用选项。写入期间转发原厂调用。补全跨槽复查及失败回滚。启用期间保持重载检查；明确失败后可切自动再选目标重试。
- 修改范围见 src/a7r3-native-ui/menu-ui 下 wifi5g.c、wifi5g.h、product.c 和 tests/test_wifi5g.c。原文件快照 night_v81/pre_fix_wifi81.zip。
- night_v81/fix1_tests.log 与 fix1_build.log 记录全套宿主测试、菜单校验及独立 ARM 构建。四个产物 SHA256 均匹配清单，主库与原 v8.1 的 NEEDED 及动态导入导出集合一致。v7、v8 和 v8.1 原件核对未变。
- 真机尚需验证 dlsym 可见性、dladdr 返回库身份、首次建组和重复开关热点、自动恢复、休眠唤醒、实际频段与传输性能。周期复核不等于全程持有动态库引用，不能排除卸载并发或首次建组早于挂钩。不要把“已挂钩”视为已连接 5 GHz。此轮未改 RAW、快门音或景深包围逻辑。
