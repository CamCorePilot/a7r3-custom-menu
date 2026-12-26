# Sony A7R III（FW 3.10）第三方增强项目 — 资深摄影师（“老法师”）综合实测评估报告

- **评估日期**：2026-12-25
- **评估视角**：横跨胶片机械/电子机身（Nikon F3/FM2、Leica M、Hasselblad 500C/M）、CCD/CMOS 专业单反（Canon 5D/1Ds、Nikon D700/D850）、现代旗舰微单（Sony A7R5/A1、Nikon Z8/Z9、Canon R5、Fujifilm GFX/X-T、OM-1）的长期实战摄影师
- **受测产物**：无探针正式包 [liba7r_menu_product_v21.so](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/check/liba7r_menu_product_v21.so)（SHA256 `e256f25eafb7f3b48c0c60f50a872cea13f83ff16e9fd28fa1929be6b861fd01`）
- **实测环境**：纯离线 WSL / `qemu-vmmotor`（`fd90af2e...`），测试脚本 [run_master_review.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/run_master_review.py)，实测轮次 `tbvm102`（UI 巡检 + 高频盲操）与 `tbvm103`（全 EXT 项巡检 + 中途强杀中止 + 混拍防呆），并综合历史全链路实测（`tbvm81`–`tbvm101`）与真机反馈。

---

## 一、总评与分项打分

先说一句公道话：**把一台 2017 年发布、素以“菜单反人类”著称的 Sony A7R III，硬生生做出闭环景深合成、内置定时 B 门、长曝 14-bit RAW、硬件实时 LUT、独立文件名前缀与现代触控卡片菜单，这在相机逆向与摄影工程圈里属于降维打击级的作品。** 尤其底层工程克制、兜底机制扎实（`DOF_ALIVE` 延迟落卡、撞墙自动退让并回中、定时 B 门 120s/异常回退），远远超出“极客玩具”的层次。

但如果真正背着它去川西抢日照金山、去海边架三脚架挂 ND1000、去棚里拍微距静物，以专业工具的标准打分如下：

| 评估维度 | 得分（满分 10） | 一句话定性 |
| --- | :---: | --- |
| **功能性** | **8.2** | 核心杀手锏（景深合成、定时 B 门、长曝 14-bit RAW、硬件 LUT、景深命名）全部直击 A7R3 世代痛点，但景深缺少步幅/单向档位、2 个 EXT 触控开关为“空壳”、自定义秒数 600 行平铺难用。 |
| **美观度与人机交互** | **6.8** | 大字高对比度对老花眼友好、信息层级远胜原厂老菜单，但**缺少背景暗幕（scrim）**、状态反馈不一致（假阳性/沉默拒绝）、缺少拍摄中进度/倒计时 HUD、默认快捷页与机身实体键高度重复。 |
| **稳定性与容错** | **8.7** | 底层状态机极其硬核：高频盲操、连续开关菜单零泄漏；中途按 `MENU` 强杀景深前缀仍安全恢复；非 BULB 档强制拒绝对防呆到位。主要风险在“强杀键与开菜单冲突”及异步快门音超长超时。 |
| **性能与响应** | **9.0** | 菜单热启 17–25 ms、关闭 10–39 ms、按键重绘 ≤ 1 ms、硬件 LUT 写入 104 ms，几乎零延迟感；但 5 张景深合成与异步任务提示节奏仍有打磨空间。 |
| **综合评价** | **8.2 / 10** | **内核已是准旗舰专业机水准，外壳与实战交互还停留在“极客原型 0.9 版”——补齐交互最后一公里即可封神。** |

---

## 二、离线 QEMU 老法师实测证据汇总

### 1. `tbvm102`：默认快捷页巡检 + 高频盲操压测
- **实测截图**：[00_liveview.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/00_liveview.png)、[01_quick_default.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/01_quick_default.png)、[02_pick_lut.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/02_pick_lut.png)、[03_quick_lut_warm.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/03_quick_lut_warm.png)、[04_pick_dof.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/04_pick_dof.png)、[05_pick_filefmt.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/05_pick_filefmt.png)、[07_after_key_spam.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/07_after_key_spam.png)、[09_after_menu_toggle4.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/09_after_menu_toggle4.png)。
- **性能实测指标（guest 时钟）**：
  - 菜单冷启动（首次打开）：`copen 65.985 → lopen 66.048` = **63 ms**；
  - 菜单热启动（第 2–5 次）：**17 ms / 19 ms / 21 ms / 25 ms**；
  - 菜单关闭耗时（`s1x → cclose`）：**10 ms / 13 ms / 25 ms / 39 ms**；
  - 方向键/选项页移动重绘延迟：**≤ 1 ms**（打开选项页 6–9 ms）；
  - 硬件 LUT 切换写入（`暖调`）：`key 68.415 → lutmo 68.519` = **104 ms**，常驻守护 `lutwk` 81 ms 后就位；
  - 28 次极速连按（0.25 s 间隔）+ 控制转盘 16 格 + 连续 4 轮快速开关菜单：**0 崩溃、0 `gdmis`、0 `uncertain`、`copen`/`cclose` 4 进 4 出完全配对**。

### 2. `tbvm103`：全核心 EXT 项巡检 + 中途反悔强杀中止 + 防呆压测
- **实测截图**：[s00_quick_all_ext.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm103/s00_quick_all_ext.png)、[s01_pick_tb.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm103/s01_pick_tb.png)、[s02_pick_tbsec_p1.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm103/s02_pick_tbsec_p1.png)、[s03_pick_tbsec_p6.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm103/s03_pick_tbsec_p6.png)、[s05_wifi5g_ch149.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm103/s05_wifi5g_ch149.png)、[s09_shutter_snd_hint.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm103/s09_shutter_snd_hint.png)、[s10_lut_custom_empty.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm103/s10_lut_custom_empty.png)、[s11_bulb_ready.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm103/s11_bulb_ready.png)。
- **压测核心结果**：
  1. **景深命名中途反悔强杀（通过，但暴露按键副作用）**：拍完第 1 张（`dnhit 90.222`）后在步进中按 `MENU` 强杀，`dsend 1 2 5` 立即中止并调用 `cg_end(&gate, 1)` 还原文件名前缀；随后单拍落卡为 `DSC00002.JPG`（前一张为 `DOF00001.JPG`，两张 7952×5304 JPEG 均完整解码），**无前缀粘连污染**。**但**按 `MENU` 强杀时同时把主菜单弹开了（`copen 93.079` 早于 `dsend 93.139`），打断了继续抢拍的节奏。
  2. **600 项「自定义秒数」翻页实测**：第 1 页 `1秒–7秒`（`s02`），连按 5 次右键翻页后仅到 `29秒–35秒`（`s03`），设定 300 秒需翻 43 页。
  3. **Wi-Fi 5GHz 状态假阳性**：底部明确提示 `5GHz：原厂函数未解析，保持自动`，但橙色卡片本体与底部预览却显示 `CH36`（`s05`）。
  4. **定时 B 门非 BULB 被拒沉默回退**：在 `1/250` 快门下选自定义秒数，底层正确拒绝（`tbe 00000009 00000002 00000001`）并回退 `TB_OPT_OFF`，但屏幕**无任何提示文案**解释原因。
  5. **自定义快门音异步反馈模糊**：选 `音效 1` 后底部提示 `快门音：已提交切换请求`，但卡片保持 `关`（`s09`），56 秒后后台超时（`audt`/`audg`）且无失败回显。
  6. **硬件 LUT 空自定义槽处理优秀**：未连电脑导入时精准提示 `自定义：先连电脑导入 LUT` 且卡片诚实维持 `原厂`（`s10`），是全项目状态反馈的标杆。

---

## 三、四大维度老法师深度挑刺

### 1. 功能性：核心很硬，细节缺“摄影师手感”
1. **景深合成缺少“方向”与“步幅”两把钥匙（最大实战遗憾）**
   - 代码中 `DS_ARG1=4, DS_REPS=1u` 被编译期写死（[check.ps1](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/check.ps1#L4)），菜单只有 `关 / 各2张 / 各3张 / 各5张 / 各10张`。
   - **老法师实战**：拍微距 90mm F2.8（景深 0.5 mm）和拍风光 16-35mm F8（景深数米）所需步长天差地别；而且风光摄影 80% 场景是**对焦在前景岩石，只需要单向往无穷远拍**（参考 Nikon Z8 / Canon R5 / OM-1 的 Focus Shift 均为“从当前对焦点单向往远端步进”）。双向往近拍不仅浪费一半快门和写卡时间，贴近物时还容易先撞近限位再折返。
2. **「自定义秒数」600 项线性列表极不适合野外作业**
   - 寒风、夜色、戴手套状态下要从 600 行里每页 7 行翻到 180 秒或 300 秒，基本不可用。
3. **「定时 B 门」拍完 1 张自动回「关」，连续长曝不便**
   - 防误触出发点很好，但拍海景慢门（同一构图连拍 3–5 张挑浪花形态）或夜景堆栈时，每次都要重开菜单再选一遍秒数，非常打断心流。
4. **2 个空壳 EXT 开关仍在菜单里误导用户**
   - 核查 [product.c](file:///c:/Antigravity%20document/a7r3_fw_v310/src/v82/menu-ui/product.c#L1254-L1299) 的 `v7_write_opt()`：`140 回放捏合缩放` 与 `178 全界面触控` 均无任何后端接线（`全界面触控` 在 `touch_poll()` 中无条件常开，`回放捏合缩放` 更是仅改内存显示值）。专业工具最忌“能点却不起作用”的假开关。
5. **78 项跳转原厂菜单的混合割裂感**
   - `v7_menu_data.c` 中 211 项里有 78 项为跳转原厂页（`kind==0`），部分常用项（如格式化卡、无线传输、自定义按键）会切回原厂红黑菜单，老法师可以理解工程取舍，但应把高频动作（至少 `格式化` / `文件格式`）做好明确 `→` 视觉区隔。

### 2. 美观度与人机交互：胜在清晰，败在“裸底”与“反馈割裂”
1. **缺少全屏半透明暗幕（Scrim），强光/杂乱背景下观感灾难**
   - 见 [01_quick_default.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/01_quick_default.png)、[02_pick_lut.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/02_pick_lut.png) 与真机实拍图：卡片之间、选项页下半部空白直接透出 100% 亮度的实时取景画面（大雪、天空、屏幕白底、灯牌直接从缝隙刺眼穿透），严重破坏高级感与专注度。
   - 对比 Nikon Z8 / Leica SL / Canon R5：全屏至少铺一层 80%–92% 不透明暗底（在 `graphics.c` 里完全可以用底层大块遮罩 `GEN_Label` 在卡片之前垫一层深灰黑底）。
2. **默认快捷页 9 格“黄金地段”被浪费了一大半**
   - 当前默认 9 格：`驱动模式 / 对焦模式 / 对焦区域 / 白平衡 / ISO / 测光模式 / 静音拍摄 / 硬件LUT色彩 / 景深合成`。
   - 前 6 个 A7R3 机身实体键（左键驱动、右键 ISO）和 `Fn` 菜单本来就一按即达，而本项目最核心的 **定时 B 门、长曝 14 位 RAW、文件格式(RAW/JPEG)、景深命名** 反而藏在深处。
3. **缺少拍摄期机内 HUD 反馈（盲拍焦虑）**
   - 景深合成跑 11 张 / 21 张时，屏幕没有 `DOF 3/11` 进度提示；定时 B 门长曝 120 秒时，没有剩余倒计时提示——老法师在黑暗中根本不知道剩几秒、有没有卡住。
4. **状态一致性“三套标准”**
   - `硬件LUT色彩` 失败回退 `原厂` + 底部提示（正确）；
   - `Wi-Fi 5GHz提速` 失败却卡片显示 `CH36` + 底部说“保持自动”（假阳性）；
   - `定时B门` 非 BULB 档被拒回退 `关` 但底部沉默（缺提示）；
   - `自定义快门音` 提示“已提交”但卡片显示 `关`（状态悬空）。
5. **微调视觉细节**
   - 选项页底部两行同时出现 `下一页 ▼` 和 `1/10 ▼`（双箭头冗余）；
   - 橙色字（`#FF6A1F`）直接叠在半透明彩底上（如选项页底部的 `硬件LUT色彩` / `定时B门` 标题）对比度偏低，改纯白或垫不透明深灰底质感立升；
   - 底部说明文案偏向入门科普（如“决定怎么拍”），对 A7R3 用户不如显示操作快捷键提示（`前拨轮切页 · 长按卡片自定义`）或当前关联参数摘要（如景深合成直接显示 `步幅:4 · 命名:DOF · 卡槽2`）；
   - 定时 B 门选项 `240秒 / 300秒 / 600秒` 建议改写为 `4分(240s) / 5分(300s) / 10分(600s)`，野外算倒易律和 ND1000 减光档位（10 档 = 1000×）一眼换算。

### 3. 稳定性与容错：工程底子极硬，修两处边界即完美
- **已实证强项**：
  - 菜单高频连按、转盘高速滚动、4 轮连续开关菜单零崩溃、零图层泄漏；
  - 景深合成近端撞墙自动回中并转反向继续拍完，两次回中残差均为 `0`（`tbvm83/84`）；
  - 景深合成中途强杀中止，已拍文件完整且 `DOF` → `DSC` 自动复位不污染后续单拍（`tbvm103`）；
  - 定时 B 门具备 `M + BULB` 强校验、二次按快门立即取消、切档 `tbdis` 解锁、120s 超时自动撤销补丁、与景深合成互斥（`dbbulb`）。
- **暴露的两处稳定性/交互边界问题**：
  1. **强杀中止景深时 `MENU` 事件穿透打开菜单**：`tbvm103` 实证 `copen 93.079` 先于 `dsend 93.139` 触发。如果景深正在运行中，按 `MENU` 或半按快门应**只中止景深合成并吞掉此次开菜单**（或把“取消连拍”绑定到半按快门/删除键），绝不能在紧急中止时弹出一整屏菜单遮住取景器。
  2. **自定义快门音异步失败耗时 56 秒且静默**：若音频后端在某机型/状态下未就绪，应缩短超时（如 3–5 秒）并在超时后把提示行更新为失败状态，而不是挂起近一分钟。

### 4. 性能与节奏
- **UI 渲染性能堪称顶级**：17–25 ms 热启 + ≤ 1 ms 焦点移动，甚至比索尼自家 A7R5 某些二级菜单还跟手。
- **景深步进性能**：真机实测 `DS_ARG1=4` 各 3 张约 16–20 秒已非常实用；若补齐“仅向远端”模式，风光场景总耗时可直接腰斩（省一半步进与写卡时间）。

---

## 四、按优先级排序的修改建议路线图（P0 → P2）

### P0（立刻修，投入极小、专业感与可信度暴涨）
1. **清理 2 个空壳 EXT 菜单项**：从 `v7_menu_data.c` 移除无实际开关作用的 `140 回放捏合缩放` 和 `178 全界面触控`（全界面触控已默认常开），杜绝“假开关”。
2. **统一 3 处状态反馈一致性**：
   - `Wi-Fi 5GHz提速`：未挂钩/回退自动时，`w5g_menu_set()` 返回 `W5G_OPT_AUTO`，严禁卡片显示 `CH36/CH149` 假阳性；
   - `定时B门`：非 M 档或非 BULB 快门被拒（`tbe`）时，在底部 `a7_hint_text` 弹出 3 秒明示 `请先切 M 档并将快门调至 BULB`；
   - `自定义快门音`：缩短未就绪超时至 5 秒并在底部回显结果。
3. **修复景深运行中按 `MENU` 中止顺带弹出菜单**：当 `ds_phase != 0` 触发中止时，抑制本次 `0xAA` 菜单弹出（或在 `ds_tick` 完成后立即 `s1_exit()`），做到“一按即停、视野不丢”。
4. **给菜单铺一层深色全屏遮罩（Scrim）**：在 [graphics.c](file:///c:/Antigravity%20document/a7r3_fw_v310/src/v82/menu-ui/graphics.c) 最底层加一层 85%–92% 不透明深灰黑底（`{16,16,20,235}`），彻底解决强光/亮色取景画面从卡片缝隙和选项页下方穿帮刺眼的问题，瞬间把视觉质感拉到 Leica/Nikon 级别。

### P1（强烈建议，直接决定老法师愿不愿意当主力机用）
5. **改造「自定义秒数」为非等距专业步进或两级选择**：
   - 方案 A（最小改动，最符合 Ponytail 哲学）：把 600 项线性列表压缩为 **~35 项摄影实战梯度**（`1,2,3,4,5,6,8,10,12,15,20,25,30,35,40,45,50,60,75,90,105,120(2分),150,180(3分),210,240(4分),270,300(5分),360(6分),420(7分),480(8分),540(9分),600(10分)`），从 86 页缩到 **5 页**，既覆盖所有 ND 减光与星野/烟花时长，又无需重写控件！
   - 方案 B（进阶）：在 `option_pick.c` 中给 `自定义秒数` 增加“左右键 ±30 秒 / 拨轮 ±1 秒”快跳。
6. **升级「景深合成」：补齐「步幅档位」与「仅向远端」模式**：
   - 新增 1 个 EXT 项「景深步幅」：`精细(arg1=2)` / `标准(arg1=4)` / `大幅(arg1=6)`（把编译期常量 `DS_ARG1` 改为运行期变量，改动不到 20 行代码！）；
   - 「景深合成」选项增加 `远3张 / 远5张 / 远10张`（或独立「景深方向」：`仅向远` / `前后双向`），风光实战耗时直接减半。
7. **重排开箱默认快捷页 9 格**：
   - 把与机身实体键/Fn 重叠的项让位给高频刚需，推荐默认 9 格：
     `文件格式(RAW/JPG)` · `优先卡槽` · `静音拍摄` /
     `景深合成` · `景深命名` · `定时B门` /
     `长曝14位RAW` · `硬件LUT色彩` · `自定义秒数`
   - 并在底部默认提示行轮显一次 `长按卡片可自定义 · 前拨轮切分类`，让隐藏神技被用户看见。
8. **优化底部信息栏视觉与文案**：
   - 去掉选项页右下角重复的 `▼` 箭头；
   - 底部标题改高对比浅灰/纯白，或由 P0 暗幕托底；
   - 定时 B 门长秒数加注分钟换算（`4分(240s)`、`5分(300s)`）。

### P2（锦上添花，冲刺 9.5 分旗舰体验）
9. **定时 B 门增加“连续模式”选项（或记住上次秒数一键复启）**：至少记住上次选过的秒数，进入菜单默认高亮上次档位，拍海景/星轨连拍少按 3–5 步。
10. **拍摄期迷你 HUD 浮层**：景深合成时在屏幕角落显示 `DOF 3/11`，定时 B 门曝光时显示 `B 00:42 / 01:00`（若受限原生取景视图层权限，可作为后续专项探索，不强求破坏稳定性）。
11. **为硬件 LUT 预置 2–3 套经得起推敲的摄影师常用风格**：除“暖调/清冷”外，给出如 `胶片正片(高反差)` / `低饱和纪实` / `星空暗红护眼`（正是此前规划用 LUT 替代独立暗红滤镜开关的收尾！），让 `硬件LUT色彩` 开箱即能出片、也能当星空夜视滤镜。

---

## 五、附：本次实测产物索引
- 实测脚本：[build/vmR3/run_master_review.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/run_master_review.py)、[build/vmR3/run_touch_fdial.py](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/run_touch_fdial.py)
- `tbvm102` 截图目录：[build/vmR3/review_shots/tbvm102/](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm102/)
- `tbvm103` 截图目录：[build/vmR3/review_shots/tbvm103/](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm103/)
- `tbvm107` 触控全分类页与长按换格截图目录：[build/vmR3/review_shots/tbvm107/](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm107/)

---

## 六、补充实测（`tbvm107` / `tbvm108`）：QEMU 原生触控打通后的全分类列表页与长按换格复核

### 6.1 QEMU 实验版外设补齐结果（不改动标准 `qemu-system-arm`）
- **A7R3 原生电容触摸屏（已 100% 打通）**：逆向 `av-cam.bin` 与 `Backup.bin` (`CX62000_UC2`) 查清 A7R3 与 A6400 的 4 处硬件差异（`i2c1 0xF2401800`、`0x20` 地址、`P5.24` 轮询/复位线、A7R3 `0x10`/`0x11`/`0x12` 寄存器协议），在实验版 `qemu-vmmotor`（`build/vmtouch.c` + `build/vmr3stable.c`，启用 `TOUCHSCREEN=1 RM3_TOUCH=1`）中实现并通过 QMP `input-send-event`（`"device": "vph", "head": 0`）实现像素级零误差触控。
- **物理三拨轮核查与补齐**：
  - **控制转盘 (`0x150701da / 0x150701db`)**：`JogTpu` `TPU ch=0`（`0xF2404014`），`[` / `]` 键 ✅ `tbvm108` 实测通过；
  - **后拨轮 (`0x1507003a / 0x1507003b`)**：`JogTpu` `TPU ch=1`（`0xF2404114`），新增 `;` / `'` 原生键盘映射 ✅ `tbvm108` 实测通过；
  - **前拨轮 (`0x1507004a / 0x1507004b`)**：已 100% 逆向锁定硬件链路——`viewUnified2.so @ 0xa01698` 将 `KEY_OTHER_RING (0x10000013)` 映射为 `0x15070040 (+a/b)`，`av-cam.bin` 开机读 `BK4 0x00F90542` 并启动 **`TPU ch=2` (`run=1`)**。但 `TPU ch=2` 的读数采样（`0x631c98a0 @ 0x6337d0b8`）与 `QID_DIAL(0x13)` 上报（`0x63605d90 @ 0x63605bb4`）挂在 CamCore/Liro 帧事件 5 门控链下，未走 `JogTpu` 独立轮询，故当前离线 QEMU 中 `,` / `.` 写 `TPU ch=2` 尚不会自动上送 `1507004a/4b`；但已修通的原生触控顶栏可完整覆盖全部 7 个分类切页验证。

### 6.2 全分类列表页与手指长按换格的老法师新增发现
已补截全部 5 大分类页（[t01_tab_shoot.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm107/t01_tab_shoot.png)、[t01b_tab_shoot_grp2.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm107/t01b_tab_shoot_grp2.png)、[t02_tab_focus.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm107/t02_tab_focus.png)、[t03_tab_play.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm107/t03_tab_play.png)、[t04_tab_conn.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm107/t04_tab_conn.png)、[t05_tab_sys.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm107/t05_tab_sys.png)）及手指长按卡片换格全流程（[t07_longpress.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm107/t07_longpress.png) → [t08_after_qedit.png](file:///c:/Antigravity%20document/a7r3_fw_v310/build/vmR3/review_shots/tbvm107/t08_after_qedit.png)）：

- **肯定之处**：
  - 7 行全分类列表密度合理、字体清晰，右侧以具体值（如 `单张拍摄` / `自动`）与白色 `→` 箭头清晰区分“菜单内直调”与“跳转原厂页”；
  - 底部三段式组条（`◄ 上一组 | 当前组(橙) | 下一组 ►`）支持直接手指点击切换（`拍摄 → 曝光` 点右箭头秒切 `驱动`）；
  - 手指长按卡片 `>= 0.7s` 触发 `lp 0x100` → 自动跳入「拍摄」列表（`qpick`）→ 轻点「ISO」→ `qsv 44B` 写入 `/tmp/a7r_quick.bin` 并自动回快捷页互换第 1 格与第 5 格，闭环丝滑。
- **新增 4 条真机级改进项**：
  1. **【P0 真机触控隐患】A7R3 固件顶部 32px 硬件触控死区导致顶栏上 2/3 点不动**：实测发现 A7R3 固件按 `BK4 0x0101003a = 17` 直接过滤 `y < 32 px` 的屏幕边缘触摸，而当前顶栏高度 `A7_TAB_H = 48`（`y = 0..47`），文字中心位于 `y = 24`——即手指正对顶栏文字点按在真机上大概率无响应，只有贴着顶栏最下缘 16px（`y = 32..47`）才触发！**建议将顶栏热区与绘制区整体下移避开 `y < 32` 死区，或将顶栏增高至 `56–64 px` 并把文字重心下沉至 `y = 36..44`。**
  2. **【P1 残留项清理】`系统 → 按键与Fn` 第 6 行仍保留「全界面触控: 关」**：与此前拍板的“触控维持默认常开、去掉该开关”不一致，且实际测试中即便系统原厂「触摸操作: 关」且该项显示「关」，触控仍能正常工作，易误导用户。
  3. **【P1 长按换格视觉态太隐蔽】**：长按卡片进入 `qpick` 模式后，顶栏与列表样式与普通浏览完全一致，仅最底行小字提示「点选要放入快捷页的项目，点「快捷」取消」。建议 `qpick` 期间把顶栏橙色高亮提示或把「快捷」字样临时改为「取消」，防止户外误以为自己切到了普通拍摄页。
  4. **【P2 字库微瑕】`系统 → 按键与Fn` 底部提示语 `给C1~C4等按键指定常用功能` 中的 `~` 被点阵字库渲染为上标短横 `ˉ`（`C1ˉC4`）**：改为 `C1-C4` 或 `C1至C4` 即可彻底消除。
