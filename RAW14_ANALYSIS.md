# RAW14_ANALYSIS.md — 离线 ARW 分析器（阶段 analyzer，2026-12-20）

只读离线工具，未联网、未连相机/USB、未部署、未加载模块。区分四个维度：压缩、容器、黑电平、有效位深；任何不支持/无证据的项一律报告 unknown，不做推测。

## 1. 工具与复现命令

- 分析器：`tools/raw14_analyzer.py`（只读解析 ARW 私有 IFD 与像素抽样）。
- 测试：`python tools/raw14_test.py` — 独立执行自动断言，11/11 通过（含合成 12 位左移、合成 14 位、压缩档、垃圾文件、标签与像素不一致、--help）。
- 帮助：`python tools/raw14_analyzer.py --help`
- 全量真实样本：`python tools/raw14_analyzer.py`（自动发现 dumps/、photos/、photos8/ 下 33 个 ARW；每文件抽样 512 像素，seed=1）。
- 机器可读输出：`python tools/raw14_analyzer.py --json`，已存档 `tools/raw14_research/analyzer_full.json`（33 条，status 全 ok）。
- 单文件：`python tools/raw14_analyzer.py --files 路径 --sample N --seed S`。

## 2. 判定维度与规则

- 压缩：私有 IFD tag 0x0103。1=未压缩；其他值仅报告「压缩、编码层未知」，不猜测编码方式。
- 容器：strip 字节数(0x0117)与宽(0x100)×高(0x0101)×2 比对；相等→16-bit 小端容器，并据此定位像素。不等→unknown。
- 黑电平：私有 IFD 无已证实的黑电平标签（候选 0xC61E–0xC621、0x0214 中仅 0xC61F 存在，type=LONG count=2，语义未证实，按 unknown 报告）；给出像素抽样 min 作为经验参考，明确标注非官方黑电平。
- 有效位深：抽样像素低 2 位非零占比≥0.2→14-bit；低 4 位全零且最大值≥16→12 位左移入 16 位容器；否则→≤12 位或未知。与 tag 0x102 交叉校验，不一致报 unknown 及原因。

## 3. 实测观察（33/33 本地 ARW，可复核）

- 33/33 判定 `14-bit-uncompressed`：8000×5320，BitsPerSample=14，Compression=1，单 strip 85,120,000 B（=W×H×2），白电平 tag 0xC61D=16383。
- 像素抽样（每文件 512 点）：低 2 位非零占比 0.725–0.775（理论随机值期望 0.75），一致为真 14 位数据，非 12 位左移。
- 抽样值域：min 497–532，max 5778–16383。min≈500 提示黑电平底噪在 14 位标度约 500 附近，但无标签证实，列为经验参考/未知。
- 与阶段 raw 的结论一致（RAW14_RESEARCH.md §2）；分析器独立复核通过。

## 4. 未知项

- 压缩档（Compression≠1）编码层：无本地样本，分析器如实报 unknown。
- 黑电平官方标签与数值：未证实。
- 0xC61F 语义：未证实。
- BULB/长曝样本：本地无，未验证。

## 5. 限制

离线静态分析；抽样非全像素扫描；「真 14 位」结论基于低 2 位统计，不等同于传感器模拟域验证。未做任何真机操作。
