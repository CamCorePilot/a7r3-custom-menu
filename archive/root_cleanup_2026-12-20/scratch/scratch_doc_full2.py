# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-09_FULL.md'
d = open(p, encoding='utf-8').read()
extra = """

---

## 14. 附：菜单模块内部结构与状态机（排查必读）

### 14.1 `mp_report`（`libproBC` 返回 1148 B）关键偏移
```
0  version   4  bytes    8  phase    12 error
16 pid       20 owner    24 reference 28 callbacks
36 registry_added        40 registry_removed  44 registry_node
48 factory_calls         52 factory_rejected  56 factory_lr
60 object    64 vptr     68 view_live
76 records_allocated     80 records_freed
128 起 route(mpr_report)：installed@+12
184 起 page(mp_page_report)：version@0 serial@8 opens@12 exits@16 active@20
     event_count@32 ticks@36 draws@40 requests@44 error@48
160 起 audio(mat_report)   484 起 graphics(a7_gfx_report)   588 起 view(a7_lean_report)
660 起 stock(mp_stock_result)   672 起 diagnostic(md_report)   1132 nonce[16]
```
- `page.draws` 被我们借用于"只读归属检查结果"：`1` = MENU 节点是我们的，`2` = 别人的，`0` = 读取失败；
- `phase`：`0 COLD, 1 INSTALLING, 2 RESIDENT, 3 REMOVING, 4 STOPPED_PINNED, 5 HOLD_PINNED`；
- `hold(N)` 的 N 是故障码（排查时对照源码里 `hold(45/54/55/56/57/58/86/88/91…)` 的位置）。

### 14.2 工厂守卫链（`factory_inner`）
依次检查：`admission`、`phase==RESIDENT`、`!view_live`、`!gfx.uncertain`、`id ∈ {0xffc,0xaa}`、
`manager==s.vm`、`refresh()`、`take()`、`registry_ours()`、`count(0xffc)==0`、
（仅 `id==0xffc` 时）`aa_current()/row_clear()/mpr_factory_context()`。
任一失败 → `factory_rejected++`，并把原因码打包进 `factory_lr` 高 4 位（调试用）。

### 14.3 页面内容生命周期
`lean_view.c`：`entry()` → `mp_view_content_open()`（建 v7 内容 + 首次 `mp_page_open`）→ `serial`；
`exit_view()` → `mp_page_exit()` + `mp_view_content_close()`（销毁内容）。
`main()` 每次 UI 帧被调用（实测 114~124 次），读 `base[5]` 的事件 id（`0x1200b001` 是帧事件，不是按键）。

### 14.4 触控钩子（`input_hook`）
- 安装：`install_input_hook()` 在 residency 时执行一次（`pViewManager` 链，见 §7.3）；
- 每次被调用：`gfx.report.bytes++`；若 `id==0x11013008` 且我们的页面已建 → 解析 ParamList 找 type=6 的 24B 数据，
  按下锁存 (x,y)，干净抬起做 12 格命中 → 写 `s.v7_selected` 并 `a7_gfx_update_caught` 重绘；
- 无论处理与否，最后都会调 prev（触控运行时或原厂）——**链式，不破坏原厂对焦**；
- 卸载：`uninstall_input_hook()` 在 `remove_step()` 里恢复原指针。

### 14.5 自愈标记
`bootmark()`：裸 syscall `open("/tmp/a7r_menu_ok", O_WRONLY|O_CREAT|O_TRUNC, 0644)` + `write` + `close`，
在 `mp_view_content_open()` 成功后写一次（每次开机一次）。`/etc/profile` 靠它判断"上次开机是否健康"。

---

## 15. 附：工作区地图（重要目录）

```
src/a7r3-native-ui/            菜单模块（本项目主体）
  menu-ui/                     product.c(主体) graphics.c(v7渲染) v7_screen.c v7_menu_data.c
                               lean_view.c(View vtable) menu_snapshot.c resident_route.c
                               native_port.c(libObj锚点) diagnostic.c page_control.c options.c
  scripts/build_ui_artifacts.py 构建（zig）
  tests/                       主机端单元测试（test_page/test_control/test_v7_menu_data…）
src/a7r3-boot-runtime/         startup-owner + boot-guard + libIMDB 扩展构建
  startup-owner/build.py       构建 owner（基线可复现装机件）
  startup-owner/autoload/      touch_owner_gate.c optional_loader.c native_loader.c
src/a7r3-full-touch/           触控运行时 V17
  touch-core/build_core.py     构建 core + 封印 A7TBM001 清单
  touch-core/src/              input_hook.cpp power_gate.c ffc_* autoload_* runtime_*
  service-sidecar/             F910 侧车 + 主机解码器 codec.py
src/a7r3-custom-shutter/       快门音/曝光观察者等 provider（音频子系统，当前有缺陷）
tools/svc/                     Senser 会话/守护进程（svc_auto.py、senser_session.py）
tools/a7r_replace_so.py        安全替换 .so + 冷启动
tools/ext2.py                 离线只读 ext2 工具
dumps/deploy/                  移交文档、profile 变体、artifacts、fw 布局
build/                         各版本构建产物（见 §5）
```

---

## 16. 附：离线验证状态（哪些跑过、哪些没跑）

| 对象 | 状态 |
|---|---|
| `startup-owner` 基线构建 | ✅ 与真机件**逐字节一致**（`fc1f5b19…`/79,208 B） |
| `test_optional_loader`（可选加载器状态机） | ✅ 35,340 项断言 / 0 失败（用 `zig cc` 在主机构建运行；本机无 clang/make） |
| 菜单模块构建 | ✅ 每次构建通过（`-Wall -Wextra -Werror`） |
| 菜单模块主机测试（`src/a7r3-native-ui/tests/`） | ⚠️ 未跑（需要 C 测试骨架，尚未在本机执行；源码自带 `run_all_tests.py`） |
| `v7_menu_data` 数据完整性 | ✅ 由生成脚本保证（`ui_prototype/export_native_data.py` 产物） |
| `build/ui-v7gfx2`（v7 布局新渲染） | ⚠️ 未上机验证（相机当前离线，等下次接线） |
| `build/ui-start`（旧快门音页） | ✅ 真机肉眼可见（第 7 轮） |
| 触控运行时常驻 | ✅ 真机验证（`stage=5`、maps 7 段、`known_core=1`） |
| 触摸钩子被调用 | ✅ 真机验证（`gfx.report.bytes` 增长） |
| 触摸命中选格 | ⚠️ 未验证（需要人手指点击） |
| 设置持久化 | ❌ 未实现 |
| 四条验收 | ❌ 未全部达成 |

---

## 17. 附：本轮（最后一次修改）改了什么

1. `src/a7r3-native-ui/menu-ui/graphics.c` **整体重写**为 v7 页面渲染器（40 label / 6 字体 / 已验证构造顺序）；
2. `graphics.h`：`A7_GFX_LABELS 8→40`，`records[6][2]/fontbuf[6][18]/font_ids[6]`；
3. `product.c`：内容创建/绘制/销毁改回 `a7_gfx_*`；`draw()` 用 `s.v7_selected`；
   触摸命中后的重绘从 `v7s_quick_caught` 改为 `a7_gfx_update_caught`（修掉一个会崩的空指针路径）；
4. 产物：`build/ui-v7gfx2/liba7r_menu_product_v21.so`（94,416 B，sha256 `a8f28e47…`，sha1 `d1049f80…`）。
"""
d = d.rstrip() + extra
open(p, 'w', encoding='utf-8').write(d)
print('appended sections 14-17')
