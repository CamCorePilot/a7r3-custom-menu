# RAW14_FEASIBILITY.md — 长曝14位RAW 可行性评估（阶段 feasibility，2026-12-20）

范围：仅本地离线证据。未联网、未连相机/USB、未部署、未安装或加载任何内核模块。本文区分「已证实（本地可复核）」与「未知」，不把离线推测当真机结果。

## 1. 证据基础（全部可复核）

| # | 证据 | 来源/复现 |
| --- | --- | --- |
| E1 | 33/33 本地 ARW：8000×5320，BitsPerSample=14（tag 0x0102），Compression=1 未压缩（tag 0x0103），单 strip 85,120,000 B = W×H×2（14 位装入 16-bit 小端容器）；白电平 0xC61D=16383；低 2 位非零占比 0.725–0.775 → 真 14 位 | tools/raw14_research/analyzer_full.json；python tools/raw14_analyzer.py |
| E2 | 菜单项「长曝14位RAW」= item idx 37，选项「关/开」（v7_options 索引 241–242），proc_id=-1（非原厂枚举），kind=2（EXT）；product.c 无任何处理逻辑（rg -i "raw14|long_exp|14bit" 无命中）→ 当前为纯占位，切换不产生任何效果 | src/a7r3-native-ui/menu-ui/v7_menu_data.c:75、v7_menu_data.h 结构定义；/tmp/rf.py 解析 |
| E3 | v7（真机定稿）与 v8.1（最新待测）构建产物均包含该占位字符串（grep -c 各 1 hit；160,392 B / 168,528 B） | build/dof-swh-v7/、build/dof-swh-v8.1/liba7r_menu_product_v21.so |
| E4 | a7r3_fl4.ko 本地不存在；全盘 *.ko 仅固件原厂模块；fl4 仅两处文档提及（HANDOFF_CODEX_2026-12-20.md:43,108、night_v81/tasks.py），无本体、无源码、无内核版本、无接口说明 | RAW14_RESEARCH.md §1 |
| E5 | 本地无 BULB/长曝（>30 s）样本；无 Compression≠1 样本；EXIF 全部 1/30 s | tools/raw14_research/tmp_arwexif.py；RAW14_RESEARCH.md §2 |
| E6 | 读出/编码层定位：av-cam.bin（BIONZ X 传感器时序）、kmod stream/stream2/usbg_stillimage/dmm、libObj.so GetRAWFileInfo 0x939EE0 与 m_contType=15、CAMERA_SCN_EXTERNAL_RAW_RECORD.so（仅文件名）；codec/vcd_firmware.bin 为视频 H.264，已排除 | RAW14_RESEARCH.md §4 |
| E7 | 长曝光降噪菜单项存在（2 选项，「处理时间同曝光」）；SDK 属性 LongExposureNR、RAW_FileCompressionType、CompRAWShootingNR | v7_menu_data.c:67,1304；device_property_list.csv:337,80-82,762-763 |

## 2. 路线评估（按证据）

### R1 社区内核模块路线（a7r3_fl4.ko）—— 阻塞
- 无模块本体、无源码、无内核版本匹配信息（E4）；无法离线评估其实现、接口与风险。
- 在内核态加载来源不明的模块属高危操作，且本阶段明令禁止安装/加载模块。
- 结论：**证据不足，阻塞**。用户已明确「最后再说」（HANDOFF §2.3），维持暂缓。

### R2 原生用户态路线（v7 式 .so 挂钩）—— 有条件可行，目标未定
- 有利：菜单占位已在 v7/v8.1 中（E2、E3）；挂钩、持久化、日志框架已在 dof-swh/wifi5g 中验证；ARW 容器格式已实证（E1）。
- 关键缺口：「长曝14位RAW」到底要改变什么（BULB 输出位深？绕过降噪介入？压缩档编码？>30 s 行为？）**本地无任何证据**（E5、E7 只给出周边菜单/SDK 属性）。出厂固件常规曝光已是 14 位未压缩（E1），因此该功能的目标差异点不明。
- 结论：**在真机对照（§4）明确目标差异前，不实现**。

### R3 build/exp-raw14-v1 离线模拟实验 —— 不执行，明确阻塞
- 判定依据：模拟需要可模拟的对象。R1 无模块可模拟（编造实现=违反「不得把离线推测当真机结果」）；R2 目标行为未知，无法定义模拟的验收标准。
- 已做的替代工作：§3 对照分析 + 复用 analyzer 的 33 样本基线（E1）。
- 结论：**未创建 build/exp-raw14-v1**，原因如上；若后续阶段取得 fl4 本体或真机对照数据，可重启。

## 3. 对照分析（本阶段完成的额外工作）

1. 占位状态对照：idx 37 在 v7 与 v8.1 中均存在且无处理逻辑（E2、E3）→ 真机当前切换该项为无操作，不存在「已生效」风险，也不存在可观测效果。
2. 基线对照：33/33 样本全部 14 位未压缩（E1）→ 若社区方案目标是「让长曝也输出 14 位」，则本地证据无法证明常规 14 位与长曝 14 位之间存在差异；差异点必须真机取证。
3. 压缩档对照：本地零压缩样本（E5）→ 「已压缩」编码层（是否无损、硬件编码器）完全未知，分析器如实报 unknown，不做猜测。
4. 降噪对照：长曝光降噪为独立菜单项（E7）→ 长曝 RAW 行为可能与该开关耦合，真机对照需 2×2（BULB/长曝 × NR 开/关）。
5. 通路对照：静态 RAW 不经过 vcd_firmware.bin（E6，已排除）→ 任何模拟/实现都应落在 av-cam.bin 时序 + stream kmod + libObj 文件层，而非视频编码器。

## 4. 真机对照计划（供后续阶段，本阶段未执行任何真机操作）

前置：真机保持定稿 v7 或回退基线；所有拍摄只读拉回分析，不改原厂分区。

- P1 长曝基线：原厂固件下 BULB/快门优先 >30 s（如 30 s、2 min 两档），长曝降噪 关/开 各拍一张；拉回 ARW 用 `python tools/raw14_analyzer.py --files <路径>` 记录 0x0102/0x0103/0xC61D/容器/低 2 位占比 → 建立长曝输出基线（当前完全未知）。
- P2 占位项行为：原厂固件下切换 idx 37「关/开」各拍一张，比对标签 → 判定原厂固件是否对该项有隐含行为（预期无，需证实）。
- P3 压缩档取证：RAW类型=已压缩 拍一张，拉回分析 0x0103 值与数据区大小 → 判定编码层是否无损/容器是否仍为 W×H×2。
- P4 降噪耦合：P1 四张样本比对黑区噪声底与 min 值 → 判定长曝降噪是否作用于 RAW 数据区。
- P5 若重启 fl4 路线：先取得模块文件并核对真机内核版本（`uname -a`）与模块 vermagic，评估签名/依赖后再决定加载方式；在此之前不加载、不模拟。
- 每张样本记录：曝光时长、NR 开关、压缩档、idx37 状态、分析器 JSON 输出；全部归档 tools/raw14_research/。

## 5. 结论

- 数据格式层（14 位、16-bit LE 容器、未压缩）已实证且分析工具就绪；功能目标层（fl4 方案要改变什么）零本地证据。
- 本阶段判定：R1/R3 阻塞，R2 待真机对照；不创建 build/exp-raw14-v1。
- 未知项如实保留：BULB 行为、>30 s 行为、压缩档编码、黑电平官方标签、0xC61F 语义、fl4 来源与内核匹配。
