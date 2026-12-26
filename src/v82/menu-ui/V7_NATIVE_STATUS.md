# v7 原生实现状态（2026-12-08）

## 已完成
1. `ui_prototype/export_native_data.py` → `menu-ui/v7_menu_data.{h,c}`：5 分类 / 26 组 / 211 项（123 enum、78 action、10 EXT）/ 592 去重选项 / 12 快捷槽；主机测试 `tests/test_v7_menu_data.c` 通过，ARMv7 交叉编译通过。
2. `menu-ui/v7_screen.{h,c}`：速调页文字版渲染器（37 Label、16/20/24pt × 白/橙 6 种字体、左轨 7 项、12 格名称+值、底部 3 段选项条、页脚）。已加入 `build_ui_artifacts.py` 源列表，ARM 编译通过；但未被视图入口引用，链接器会裁掉，所以产物 hash 未变。

## 关键架构事实（本轮发现）
`liba7r_menu_product_v21.so` 不是"dlopen 即显示"：`A7ProductViewFactory21` 由 ViewManager 调用，而模块的注册/启动依赖 host 协议——`a7r_menu_product_v21()->start(mp_bind*)`，host 是 `a7r3-boot-runtime` 的 libIMDB 扩展。纯 RAM 场景没有 host，模块不会被启动。

## 下一步（按顺序）
1. 独立探针 `libproV7.so`（`libsencore` ProductInfo dlopen 通道，无需 host）：
   - 导出 `commandFA01(packet)`：在进程内读 `/proc/self/maps` 定位 libObj 基址，按 `native_port.c` 的偏移表绑定 `a7_gfx_api` 函数指针（malloc/free 用 libc），调用 `v7s_create` + `v7s_quick(0)`，在现屏幕上画出 v7 速调页文字版。
   - `commandFA02`：方向输入 → 改选中格重绘；`commandFA03`：销毁 layer/labels。
   - 位置：`menu-ui/probe_v7.c`；构建目标加到 `build_ui_artifacts.py`（链接 libc/libdl，`-nostdlib` 保持），产物 `libproV7.so`。
2. 上机：服务模式 → 临时把 `libproV7.so` 放到 `/usr/lib/libproV7.so`（独立新文件，不覆盖原厂文件）→ 通过 senser ProductInfo 触发 dlopen → 看屏幕；测完删除文件并重启清内存。
3. 验证通过后再接 host 协议（boot-runtime）做正式菜单模块；矩形/图标绘制、值读取（BackupManager）随后。

## 红线提醒
- 不覆盖 `/usr/lib` 任何原厂文件；新文件用完即删；不写 `/etc /setting /system`；不碰 `im.elf`/`libObj.so`/`viewUnified*`。
- 进服务模式的型号名必须由用户本人输入。

## 探针已构建（本轮）
- `menu-ui/probe_v7.c` + `libproA7.so.map` → `build/native-ui-v7/libproA7.so`（28,004 B，sha256 a1e90f7c...，导出 `commandA700`，DT_RELCOUNT 已归零，needed = libc/libgcc）。
- `tools/svc` 新增 `probe <hex>` 命令（ProductInfo A7/00 → libproA7.so），离线测试 14 项通过。
- 探针 op：`01` 初始化并绘制、`02` 上、`03` 下、`04` 左、`05` 右、`06` 状态、`07` 销毁；16 字节载荷，回复 8 字节（status/选中格/label 数/op/libObj base）。

## 上机步骤（需用户启动服务模式）
1. `mount -t tmpfs ... /tmp_bt`，push `libproA7.so`，openssl 校验 sha256。
2. `cat /proc/mounts` 确认 /usr 挂载点；`mount -o remount,rw /usr`。
3. `cat /tmp_bt/libproA7.so > /usr/lib/libproA7.so && sync`，确认大小。
4. `probe 01` + 15 个 0 → 屏幕应出现 v7 速调页文字版；`probe 03` 等移动选中格。
5. `probe 07` 销毁；`rm /usr/lib/libproA7.so`；`sync`；`mount -o remount,ro /usr`；核对文件已删、挂载回 ro。
6. 结束 `quit-leave`，拔电重开一次（清进程内 dlopen 状态）。
