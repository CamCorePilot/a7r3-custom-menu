# RAW14_RESEARCH.md — 长曝14位RAW 只读研究（阶段 raw，2026-12-20）

范围：仅本地离线研究。未联网、未加载任何内核模块、未连接相机/USB、未部署。所有结论区分「实测（本地文件可复核）」与「未知」。分析脚本归档于 tools/raw14_research/（python，只读解析 ARW 头与像素）。

## 1. 存在性检查

| 对象 | 结果 | 证据路径 |
| --- | --- | --- |
| a7r3_fl4.ko | **本地不存在**。全盘 *.ko 检索仅命中固件原厂模块；文件名与文件内容均无 fl4 记录 | unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/kmod/、nflasha7_unpacked/kmod/ |
| a7r3_fl4.ko 的描述来源 | 仅两处提及，均为本项目文档，无模块本体、无内核版本说明 | HANDOFF_CODEX_2026-12-20.md:43,108（「社区依赖内核模块 a7r3_fl4.ko；内核版本匹配性与安全风险未确认」）；night_v81/tasks.py jobs['raw'] |
| tools/raw14* | 阶段开始时不存在；本阶段新增 tools/raw14_research/（8 个只读分析脚本） | tools/raw14_research/ |
| 本地固件 | Update_ILCE7RM3V310.exe（313 MB）+ 已解包树 | unpacked/firmware.tar_unpacked/、unpacked/updater.img_unpacked/、dumps/usr_img*.img |
| 本地 ARW 样本 | 33 个（dumps/ptp_shots、ptp_shots9、ptp_dl、photos/） | 见 §2 |
| 社区资料（本地副本） | Sony-PMCA-RE 仅在日记中被引用（无本地代码副本）；SDK 属性表本地有副本 | src/a7r3-experiment-diary/Sony-A7R3-固件改造完整实验日记.md:312,620；tools/sdkwork/html/_static/device_property_list.csv |

## 2. 本地 ARW 实测（可复核）

复现：python tools/raw14_research/tmp_arwscan.py（全部 33 个文件）、tmp_arwpix.py（像素抽样）。

- 33/33 样本一致：8000×5320，**BitsPerSample=14**（私有 IFD tag 0x0102），**Compression=1（未压缩）**（tag 0x0103），PhotometricInterpretation=32803（索尼 CFA），单 strip，85,120,000 B 数据区 = 8000×5320×2，即 **14 位装入 16-bit 小端容器**。
- 满量程白电平 tag 0xC61D = 16383（2^14−1），佐证 14 位标度。
- 像素抽样（ptp_shots/DSC00001.ARW，200 随机像素）：值域 530–4550，**154/200 低 2 位非零 → 真 14 位数据，非 12 位左移**。
- 读出窗口相关：0x7010/0x7011=8000/4000，0x74C7/0x74C8=0/7952，0xC620=7952（含义未经官方文档证实，列为未知项）。
- EXIF：ExposureTime=1/30、ISO=400、固件串「ILCE-7RM3 v3.10」、SonyModelID(0xA005)=42966。样本均为常规曝光，**无 BULB/长曝样本**。
- 文件体积差异（85,517,312–85,640,192 B）来自元数据区长度，数据区恒为 85,120,000 B。

## 3. 机型模式证据矩阵

| 维度 | 本地证据 | 可复核路径 | 未知项 |
| --- | --- | --- | --- |
| BULB | 无本地样本、无实验记录；菜单数据无 BULB 项 | — | BULB 输出位深/容器、长曝降噪是否介入，全部未知 |
| 曝光时长 | 样本均 1/30 s；日记提及长曝写卡时快门音滞后（非时长数据） | tmp_arwexif.py；实验日记:1054 | >30 s 曝光行为未知 |
| 降噪（长曝） | 菜单项「长曝光降噪」2 选项，描述「长曝光后额外降噪，处理时间同曝光」；SDK 属性 LongExposureNR、CompRAWShootingNR | src/a7r3-native-ui/menu-ui/v7_menu_data.c:67,1304；device_property_list.csv:337,762-763 | 降噪对 RAW 位深/噪声底的实际影响未知 |
| 快门 | 菜单「电子前帘快门」idx271、「静音拍摄」idx269；固件 UI viewShutterSpeed.uxc | v7_menu_data.c（电子前帘/静音行）；nflasha15_unpacked/share/app/viewShutterSpeed.uxc | 机械/电子/静音组合与 RAW 通路的关系未知 |
| 压缩 | 菜单「RAW类型」=已压缩/未压缩；**33 个本地样本全部为未压缩(Compression=1)**；SDK RAW_FileCompressionType | v7_menu_data.c:71,485-486,1308；device_property_list.csv:80-82；tmp_arwscan.py | 「已压缩」档的编码层（是否无损、硬件编码器）无本地样本与实证 |

## 4. 读出/编码层候选（本地固件，只读定位）

1. **传感器读出**：IMX251。BIONZ X RTOS av-cam.bin（18,268,416 B）负责传感器时序与 SGC/PIG/RC4K 管线；日记已实证 C_ImagerCtrl_IMX251（46 模式、运行期时序覆写槽 0x6402F4E0、读出耗时计算 0x635CA140）。路径：unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha3_unpacked/av-cam.bin；日记:126,1209-1212,210,1636。
2. **静态图像流/文件层**：内核模块 stream.ko、stream2.ko、usbg_stillimage.ko、dmm.ko（nflasha15_unpacked/kmod/）；用户态 libObj.so 的 GetRAWFileInfo 0x939EE0、m_contType=15（RAW）判定（日记:2031）。
3. **场景/外部 RAW 记录**：nflasha15_unpacked/scenario/CAMERA_SCN_EXTERNAL_RAW_RECORD.so（仅文件名证据，未反汇编）。
4. **视频编码协处理器**：codec/vcd_firmware.bin（MIPS32，H.264）——与静态 RAW 无直接关系，排除于 RAW 通路。
5. **编码结果（实测）**：未压缩 14-in-16 LE 单 strip（§2）。压缩档编码层未知。

## 5. 结论与未知项汇总

- 本机出厂固件下，常规 ARW 已是 14 位未压缩容器；「长曝14位RAW」菜单项（内部 idx 241，见 v7_menu_data.c:75）与社区 a7r3_fl4.ko 方案的具体目标（绕过何种限制/处理）**无本地证据**，不得推测。
- 未知项：a7r3_fl4.ko 来源/内核版本/实现；BULB 与长曝降噪的 RAW 行为；「已压缩」RAW 编码层；SR2SubIFD 加密色彩标签内容（日记仅记录色彩结构）；IMX251 模拟 ADC/SubLVDS 带宽上限（日记:1624 明确未证）；0x7010/0x74C7 窗口标签语义。
- 后续阶段（analyzer）可直接复用 tools/raw14_research/tmp_arwscan.py 的解析逻辑做只读抽样。
