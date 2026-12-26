# B 门 14 位 RAW：v7 菜单第 37 项离线实现记录（2026-12-22）

范围：离线实现 + 仿真机验证。未连接相机、未部署、未刷机。真机定稿 v7 未被改动。

## 1. 做了什么

- 新增 `src/a7r3-native-ui/menu-ui/bulb14.h` / `bulb14.c`：社区公开补丁窗口的纯逻辑实现
  （96 字节 ORIG/PATCH，6 个半字，9 个字节不同；VA `0x6390bafe` → PA `0x0390bafe`，`PA = VA - 0x60000000`）。
  访存接口可注入（`struct b14_ops`）：`b14_state()` 返回 0 原版 / 1 已打补丁 / 负值错误；
  `b14_set(on)` 先校验窗口再写 6 个半字，写后回读，不符则回滚并报 `B14_EIO`。
- `product.c` 接线（`#ifdef A7_BULB14`）：`b14_item()` 按名字定位第 37 项「长曝14位RAW」；
  `v7_write_opt` 里 `if(idx==b14_item())cand=b14_menu_set(cand)`；`b14_boot_tick()` 启动时查询实际窗口状态并同步菜单显示值。
  真实访存用 `/dev/mem` + `pread64/pwrite64`（syscall 180/181，`tsc6` 六参封装，r3 对齐空位、r4:r5 放 PA）。
- `tests/test_bulb14.c` + 接入 `run_all_tests.py`：数据一致性（9 字节差异）、状态机、幂等、
  未知窗口拒绝、回读失败回滚、IO 失败、无 ops 参数校验。
- `scripts/build_ui_artifacts.py` 的 `mp_sources` 加入 `bulb14.c`。
- 测试构建专用自检钩子 `#ifdef A7_BULB14_SELFTEST`（在 `b14_boot_tick` 里做 原版→补丁→回读→还原），**不进产品构建**。

## 2. 离线验证结果

| 项 | 结果 |
| --- | --- |
| 宿主全套测试 `run_all_tests.py`（含 `test_bulb14`） | 全过 |
| 不带 `A7_BULB14` 的构建对照 | `169584 B`，SHA256 `418e8f6a2c4127f3…` = v8.1-fix1，**逐字节一致，无回归** |
| 带 `A7_BULB14` 候选库 `build/bulb14-cand1/` | `171464 B`，SHA256 `6249346ac9a0fdd0…`（未部署） |
| 仿真机：启动读取窗口 | `b14b 00000000` = 读到原版窗口（PA 0x0390bafe 与社区 ORIG 字节一致） |
| 仿真机：自检构建 `build/bulb14-selftest/` | `b14t1 0 1`（写补丁 OK，回读=补丁版）、`b14t2 0 0`（还原 OK，回读=原版） |

仿真机用的是同一份 `av-cam.bin`（SHA256 `35e3ff3f…`）与同一套索尼内核，`/dev/mem` 读写都走通。

## 3. 仍未证实 / 风险

- **真机缓存一致性**：用户态 `/dev/mem` 写入走内核线性映射，但**无法从用户态对内核地址做 I-cache 失效**
  （社区 kmod 用 `stop_machine` + `on_each_cpu(invalidate_instructions)` 做了这件事）。真机上补丁是否立即生效、是否会被 I-cache 旧指令掩盖，未知。
- **成片是否真 14 位**：没有任何 B 门前后 ARW 样本；社区声称"开长曝光降噪时回落 12 位"在源码中无对应逻辑。
- **真机菜单交互**：第 37 项在实机/仿真菜单里的点击切换路径未测（仿真里只测了模块侧闭环）。
- 需要真机验证时另行授权；候选库 `build/bulb14-cand1` 未部署。

## 4. 如果上真机验证（未执行）

1. 授权后用现有部署工具把 `build/bulb14-cand1/liba7r_menu_product_v21.so` 部署（保留 v7 回滚点）。
2. 固定光源、手动曝光、静音关、未压缩 RAW、长曝降噪关；拍 ①普通定时 30s ②原厂 BULB ③开启后 BULB 同时间，拉回 ARW 用修正后的 `tools/raw14_analyzer.py` 比对。
3. 另拍长曝降噪开启组验证 12 位回退是否仍在。
