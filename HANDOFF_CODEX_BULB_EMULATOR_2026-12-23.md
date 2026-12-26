# 移交 Codex：v8.2 全成果总览与 QEMU 定时 B 门验证任务（ILCE-7RM3 FW 3.10）

日期：2026-12-23
移交方：Qoder

## 1. 本次任务目标与边界

用户希望把真机上的**定时 B 门问题**放到虚拟机里测，特别是：

- 真机当前版本（`e07fa58c…`）出现过“第一次按快门拍普通照片、第二次等待后再按才走定时 B 门”的问题；
- 本地离线修复/优化版（未部署）包含：布防自动撤销/120 s 超时、非 BULB/脱离 BULB 校验、DOF 拒绝 BULB、trace 轮转、自定义秒数布防中重布防，以及针对“第一次按拍普通照片”的触发/瞬时事件修复。

用户先问“现在能不能在虚拟机测 B 门”，我们说明了还缺 BULB 模式条件；用户随后明确要求“那你搞呗”去把它做出来，并在开始调查后要求移交 Codex。因此 Codex 的任务是：**推进使虚拟机可测定时 B 门的路径（改模型、补模式输入、或受控 VM 探针），不要动真机。**

硬约束：
- **真机不要刷、不要部署**。当前真机 active 是已验证的 `e07fa58c…`（211,412 B）。
- 本地 `build/v82-final/liba7r_menu_product_v21.so` 现在已经是本地离线版（212,724 B，SHA256 `3a19ceaef74d4d1b48e11dca9e7ff2c9fd30b231488016d3b4f99ea98eb5a0ba`），**未真机验证，不要擅自部署到真机**。`verify_v82.ps1` 默认也输出到 `build/v82-final`，重跑它会覆盖本地文件；测试请指定其他 `--out-dir`。
- 任何 VM 专用探针构建（含绕过 `tb_bulb_ready`、注入假按键、探测 trace、`A7_V82_PROBE*` 等）**严禁部署到真机**。
- 建议所有 VM 专用代码都放在 `#ifdef A7_VM_TB_PROBE`（自定义宏名亦可）之下，正常构建默认不含它。
- 本次定时 B 门验证若改变主模块代码，必须保证已有真机通过功能不回退（见下一节完整清单：命名/DOF/D01、定时 B 门 v3、14-bit B 门、WIFI5G 菜单）。

## 2. 上次移交回来之后到现在的全部成果（完整时间线）

> 范围：自 2026-12-22 收到 Codex 移交文件 `HANDOFF_QODER_V82_CARD_BULB_2026-12-22.md`（以及同日 16:16 我方回交 `HANDOFF_QODER_V82_BACK_2026-12-22.md`）之后，Qoder 在 `src/v82` 上完成的所有产品、真机与仿真成果。历史移交文件不要覆盖。
> 当时的基线：`src/v82` 正式基线主库 180,500 B SHA256 `5c0808ce…`（备份在 `build/v82-offline-baseline/` 与 `backups/v82-src-baseline-20261222/`）；封存 v7.1 测试包 `backups/v71-test1-abba41ce1a44.zip`（263,528 B）未动。统一原则：既有 LUT、景深包围、bulb14、快门声、Wi-Fi、触摸链保持工作；未验证功能默认关；探针构建永不部署。

### 2.1 长曝 14-bit RAW（`A7_BULB14`）：已集成在当前真机版本中

- 它是独立功能，和“定时 B 门”不是一回事。Sony 原厂在 BULB 或长曝降噪开启时把 RAW 降到 12-bit；社区补丁在 `av-cam.bin` 的 96 字节窗口（VA `0x6390bafe` → PA `VA - 0x60000000` = **`0x0390bafe`**）改 6 个半字：
  - `+0 0xd02a→0xd005`、`+12 0xe024→0xbf00`、`+22 0xbb1b→0xb9fb`、`+88 0xf894→0xf8d4`、`+90 0x37f6→0x31b8`、`+94 0xd0d6→0xd0db`。
- Qoder 的用户态实现：`src/v82/menu-ui/bulb14.c` / `bulb14.h`（ORIG/PATCH 96 字节窗口、状态检查、写 6 个半字后回读、失败回滚；可注入 `b14_ops` 供测试），`product.c` 的 `b14_menu_set` 接到菜单「长曝14位RAW」（宏 `A7_BULB14`），真实读写走 `/dev/mem` + `pread64/pwrite64`（syscall 180/181，用 `tsc6` 传 64 位偏移，r3 对齐填充）。这推翻了早期“用户态 `.so` 到不了 av-cam”的错误判断。
- 验证：
  - 模拟器（同 `av-cam.bin`）实测：原窗口读到 ORIG，patch 成功回读 patched，restore 成功回读 ORIG（`b14b`、`b14t1`、`b14t2`）。
  - 真机 ARW 样本 `DSC01198–01204`（`DCIM/10061222`，在 Codex 轮次分析确认）：开启时 `DSC01198`（30 s）、`DSC01200`（22 s）、`DSC01203`（127 s）为 **14-bit**（`phase_step=1`）；关闭后 `DSC01199`（21 s）、`DSC01201`（29 s）、`DSC01202`（112 s）、`DSC01204`（139 s）恢复 **12-bit**（`phase_step=4`）。>30 s BULB（112/127/139 s）也正常 12↔14 位翻转。分析工具 `tools/raw14_analyzer.py` 已修正（44/44 测试），旧的错误“14 位”判定已撤回；证据 `build/v7-b14-test1/ARW_1198_1201.json`、`ARW_1202_1204.json` 与 `BULB14_OFFLINE_IMPLEMENTATION_2026-12-22.md`。
  - 未单独探过的点：长曝降噪的交互、RTOS 补丁遇断电的安全性；该代码未变地集成进后续所有 `A7_BULB14` 构建（含当前真机 `e07fa58c`）。

### 2.2 自动命名（景深命名）：从 v1 到 v4 修复链、D01 组与回绕结论

菜单：「景深命名」组下项目 `景深命名`（`A7_DOF_CAMNAME`），选项 `关 / DOF / D01组`，默认 `关`；只有进入 DOF 包围（`cg_begin → flow_start`）后才改前缀，结束后恢复原前缀（超时不留死锁）。核心后端为 `src/v82/menu-ui/dof_cam_source.c`（禁止假源 `dm_source`）。

后端逆向与落地（均已用于真机通过版本）：
- **写前缀**：`ObjIf::GetInstance("ObjCntMgr",0,&obj)` + `IssueCommandSync`（对象消息 `0x3700/0x1040`，`ParamArray<char,35>` tag `0x1083`、长度 3），vtable slot `+0x14` 必须等于 `lo_bias+0x85ba38`，其中 `lo_bias = (dlsym(0,"ObjCntMgr_Init") & ~1) - 0x87bf1a`；结果 `GetParam(res,0x1001,7)` 若存在必须为 0。
- **读前缀**：`holder = *(obj+0x57f0)`，调用 Thumb `(lo_bias+0x85b904)|1`（参数 `(holder,dst,4)`），校验 `*(h+0x1c)` 非空、`sz=*(h+0x20)` 在 3..64。
- **卡文件扫描**：卡不在 Linux `/proc/mounts`（且不能直接读 `/dev/mmca*p1` 块设备，MMCD 会 I/O error）。用 `libInfraFsys.so` 的 `Fsys_GetMountDrives`（bit b = 盘符 `'A'+b`，只留有 `DCIM` 的盘）、`Fsys_FindFirst(path,0x80,fb)` / `Fsys_FindNext(fb)`（返回 0 成功，非零 `0x8001xxxx` / `0x80010003` 结束/错误；`fb` 大小 `0x828`，文件名指针 `*(char**)fb`（常指向短名 `fb+0x4a2`，无短名则 LFN `fb+0x4af`），属性 `fb[0x26]`（`0x10` 目录、`0x08` 卷标跳过）；底层经 Thumb `0x1d930` 转换）。`start = max_existing_serial + 1`，上限 `DN_SERIAL_MAX=9999`；轮询精确匹配“前缀一致且序列号等于 pending”，文件确认或 `capture==0` 即停（RAW/JPG 同名兄弟不误判）。

逐版问题与真机证据：
1. **v1（`bb3a517a…`，195,352 B，SHA1 `bb3a517afbe5c304d7d63fbd591f6e0c0f28186f`）**：通过修复后的 `deploy_and_verify.py`（原子 `mv` + 预建 `.prev` 硬链接，成功 `remount,ro /usr`）部署。截图证实前缀能改成 `DOF`，但连拍卡住：trace `dnmax 0 1 0` → `ds_phase=5` 死等 30 s。
2. **v2（`6030c893…`，195,672 B）**：根因是 `make_path` 无条件插入 `DCIM`，去扫 `<L>:\DCIM\*` 里名为 `DCIM` 的子项 → `card_nroots=0`。修复为 `make_root_path`（`<L>:\*`）、DCIM 子目录按序号降序（最新目录优先）、每 tick 预算 15000、ready 时一次 `refresh_roots()`，新增 `fsm`/`dnsee` trace，并写了白盒测试 `build/v82-minname/test_dof_cam_host.c`（先红后绿）。
   - 真机 v2 trace 证据：`fsm 00000007 0 1`（挂载掩码 0x7，找到 1 个带 DCIM 根）、`dnmax 000004c0 000004c1 1`（max=1216 → start=1217，接在 `DOF01216` 后），旧文件被 `dnsee 1216 1217` 正确排除。
   - **v2 另一个死锁**：还没按物理快门就退回菜单（`ds_phase==1||ds_phase==7`）时，`cg_begin` 已预占中心帧，`flow_abort` 看到 outstanding `capture/pending` 会把 `dm.blocked=1` 永久锁住 → `nm_menu_set` 开不了、改前缀被拒（`dnerr 0000000a` = `DN_ELOCK`）。修复：新增 `dof_menu_drop_unshot(txn)`，在未触拍退出的 `ds_phase==1/7` 中调用；已触拍的帧仍保留在途确认逻辑。测试 `test_drop_unshot.c` PASS。
3. **v3（`12fe1e025e3543e417c05a0ebc1d26b708ae73ef`，195,944 B）端到端真机通过**（PC 读卡器直接读 SD `DCIM/10061222`，零相机 USB 接触）：
   - 连续三组 K=3（2K+1=7 张）自动景深包围全部成功：`DOF01218–01224`、`DOF01225–01231`、`DOF01232–01238`，序列号连续、ARW+JPG 成对完整，每帧约 2–4 s（说明每帧都被确认后才步进，否则 30 s case-5 超时会中止）。
   - 随后把「景深命名」切回「关」，相机正常写 `DSC01239–01244`，证明前缀被还原；整条序列从 `01205` 到 `01244` 连续无空洞。
4. **编号回绕结论与 v4 加固（`70ab3c72b0351011b86d5eec8879990977e48608`，196,392 B，SHA256 `188934869e85be1c4c025c5c46ebbf0414139ec72f0b712107d06b7334641ebd`，目录 `build/v82-naming-v4`）**：
   - `libmpr.so` 静态逆向：`CommonDcfMsv` 构造（`0x4213d4`）设 `m_maxRecFileNum=0x270f=9999`；`GetNextRecNum`（`0x421fcc`）为 `cmp newFileNo, m_maxRecFileNum; movhi fileNo=1`，到 9999 后新目录号 `maxDirNo+1` 并回 `0001`；目录号 `>=0x3e8(1000)` 才报错。即 9999 → 下一文件夹 `00001`，**不会溢出爆掉**（静态 RE + 宿主测试确认，未实拍一万张）。
   - `cam_next_serial` 只看最新数字目录代（按目录前三位 `100/101…` 分组，扫该代所有目录，回退全扫）；最新目录最大号为 9999 时预测回绕 `start=1`（trace `dnroll` 而非报错）。宿主测试覆盖普通 1213、跨代 `100` 目录 9999 后已有 `101` 目录 1/2 → start=3、封顶最新 9999 → start=1。
5. **`D01组` 真机通过（v4 active，SD 卡文件证据）**：
   - 第一组 `D01`：`D01` 前缀 7 张（01245–01251，22:24:02–22:24:24，K=3）；
   - 同开机第二组自动变成 `D02`：01252–01266（15 张，22:24:58–22:25:46）；
   - 关闭命名后：`DSC` 01267–01271（5 张）；
   - 再开 `DOF`：`DOF` 01272–01278（7 张，K=3）。
   - ARW+JPG 成对，序列号 `01244→01278` 连续无重号/空号；组号随组递增，重启后组计数器（内存态）重置回 `D01`（组号上限 `DN_GROUP_MAX=99`）。

### 2.3 原厂命名规则与前缀存储（仿真 stock 菜单成果）

- 在模拟器原厂菜单实测可设置并回读前缀（`DSC`→`DOF`→`QZX`，关闭重开仍在）：`m` 开关菜单；`right` 只在当前 tab 内翻页，切 tab 需先 `up` 到 tab 栏再 `right/left`；「Set File Name」路径在 Setup 第 5 页。keypad 初始焦点是 Cancel，字母组连按循环（DEF×3=F 等），确认页需 `down` 后 `ret` 才应用。快速驱动可用 `emu_menu_probe.py` 的 HMP snapshot `save/load`（避免每次冷启动）。
- **文件名长度规则**（编辑器预览实测）：sRGB = 3 字符前缀 + 5 位编号（`DOF01234`）；AdobeRGB = 下划线 + 3 字符前缀 + 4 位编号（`_DOF1234`），总长都是 8。因此 `D01` 前缀在 AdobeRGB 下表现为 `_D01` + 4 位数字。
- 只读内存探针（`A7_PFX_PROBE` 诊断构建）显示前缀在内存中有 **2 处存储同时变化**（像同一设置的两份存储，不是每个卡槽一份）；未做双卡对照，不能据此断言卡槽独立。该探针只在诊断构建用、不进产品。

### 2.4 定时 B 门（`A7_TIMED_BULB`）：失败路线的坑 + 当前通过架构的来源

菜单与参数：
- 「系统」下「B门定时」组：「定时B门」与「自定义秒数」两项。固定档为 `45 / 60 / 90 / 120 / 180 / 240 / 300 / 600` 秒，加 `自定义`（`TB_OPT_CUSTOM=9`）；自定义秒数内部索引 0..599，真实秒数 `tb_custom() = tb_sec_saved + 1` 即 **1..600 s**。
- 当前 `product.c` 用中文名称查找 `tb_item()`/`tb_sec_item()`（最初静态 idx 208/209）；依赖 `A7_DOF_SWH` 提供 `ds_key`/`DS_KEY_S1/S2` 等符号解析（源码顶部对缺宏自动 `#undef A7_TIMED_BULB` 保护）。

**A. 已放弃的旧路线（`GetPhyKeyStatus` 采样 + `ds_key` BLE S1/S2 注入）——Codex 不要再走回头路：**
- 早期初版（`ce24a690…`，199,492 B）经 Codex 风险审查指出问题后修过：2 s 布防后消隐、`CG_RELEASING` 超时退出（后改为 3 s `CG_RELEASE_TIMEOUT_MS`）、宏依赖保护；这些机械修复正确，但物理触发模型本身有根本问题。
- 真机连败过程（均有部署备份和卡/EXIF 证据）：
  - `79d86b47…`（松开沿触发）：松手才拍成普通照片——BULB 必须在按下沿已进入保持时才有效。
  - `153ea41e…`（按下沿，未 `ds_resolve`）：纯定时 B 门 boot 里 `ds_alloc/ds_send` 为 NULL，`tbpr 0000000b`（`DN_INTERNAL`）；`9eb2326f…` 在 `tb_resolve()` 开头补 `ds_resolve()` 后能触发，但出现**自发连拍**（`DSC01279–01290` 在间隔 8–32 s 连续多拍）。
  - `e8804a8a…`（单调用单调时间去抖 ≥200 ms、每按一次只触发一次、只在 100 ms 定时器采样）：用户只按一次仍拍出 **7 张 `DSC01291–01297`**（EXIF 曝光时间依次约 `0.1 / 21 / 36 / 0.1 / 36 / 58 / 26` s），且曝光中按快门不能取消。
  - 后续 `b8ce2f4c…`：`DSC01298` 0.1 s（半按触发注入 S2 先拍普通照片）、`DSC01299` **144 s** 一直长曝直到用户强制关机。trace 还证实「自定义秒数」被读成 1 s 不是用户选错，而是 `a7_v7_values_reset()` 每次开菜单把 item 209 清零（后来用静态 `tb_sec_saved/tb_opt_saved` 修好）；一次物理按对应 12 次 `tbpr` 启动、`CG_RELEASING` 15 s 内 673×2 次 `dsk` 重试刷满日志后 `tbrelto`。
- 根因结论：`GetPhyKeyStatus` 的 `0x1f4` 与 `0xa7` 返回相同且抖动大，分不清半按/全按；注入的 S1/S2 保持能让 BULB 不松，但旧释放路径（BLE 键 + UIPC 包 + `captureStatus` 确认）在该设计下不可靠，加上自动重布防与残余按键状态造成连拍。社区可靠方案是内核模块拦截 RTOS S2 release + 按键回调（`a7r3_long_exp.c`），当时为避开内核模块风险，转向纯用户态 GOT hook 新路线。曾把真机回退到干净命名 v4。

**B. 当前可用的纯用户态架构（GOT hook 截真实按键 + `/dev/mem` S2_OFF 补丁），演进与真机证据：**
- 地址与包格式细节统一见本文第 6 节；核心思路是 hook `libObj.so` 的 `osal_rcv_msg_tmo`（QID `0x007a0020`）拿到**真实物理 S2=0x00a7** 的按下/松开消息，`S2_OFF` 用 `/dev/mem` 打 `0xb9bc→0xe017` 补丁跳过松手结束处理；结束时先恢复补丁，再向 RTOS QID `0x00040193` 发一次 12 字节 UIPC 包 `{5,0,0x0f,0xd0,0,0,0,0,1,0,0,0}`（通过 `osal_valloc_msg_wait(12,100)+osal_snd_msg`，与社区一致，不再带 `m[-1]`）+ 物理键状态消息，并用 `captureStatus()` 与分阶段 `stopCapture` 兜底。
- 版本演进：
  1. **`77050396…`**（`build/v82-combined`，202,116 B，SHA1 `77050396eae62a919239635350b3173adac51392`）：首个纯用户态 v2，部署并真机测试；测试后暴露出“B 门后菜单被锁、必须再拍普通照片才恢复”的问题。随后 `90e28221…` 改为单次释放（不每 200 ms 重发 raw s2_off）、80/30/30 ms 分阶段 `stopCapture(1)/(0)/(4)`、曝光中吞 S1 松开。
  2. **`f772bc0b19a0c5a5c0b23c449bb220c06ba6e655`**（202,724 B，SHA256 `15f1226b…`）修复“拍后菜单锁死/要拍普通照片解锁”：根因是释放时发送的键码用了 BLE 键 `DS_KEY_S2=0x1c000005` / `DS_KEY_S1=0x1c000004`，而物理快门松开要发**物理键码 S2=0x00a7 / S1=0x01f1**（加 `TB_KEY_PASS_TAG=0x5a3e0001`，hook 见 tag 清掉后放行给固件）。`tb_key_state()` 固定发物理 `0x00a7=0`（若吞过 S1 松开则补 `0x01f1=0`）。
     - 真机 PASS：自定义 10 s、自定义 15 s、固定档 45 s 全部正确；SD `DCIM/10161223` 中 `DSC01309` ARW ET=10.0 s、`DSC01310` ET=15.0 s、`DSC01311` ET=45.0 s，ARW+JPG 成对，无多余/失控帧；**B 门结束后菜单立即能开**，不再需要先拍一张普通照片解锁。用户确认之前的准备普通照 `DSC01307`（1.0 s）/`DSC01308`（0.1 s）是用户自己拍的。
  3. **`c5c62f4a4bca14c5f6fbe21249d7fa8ae3567fcd`**（203,268 B，SHA256 `0eb6f37f…`）增加“真 BULB 判定”：新增 `viewUnified2.so + 0x008cb978` 的 `DataService::read`（`_ZN11DataService4readE9DM_DATAIDPv`，已核实 `R_ARM_JUMP_SLOT`）GOT hook；在原始读之后，当 `DM_DATAID_SHUTTER_SPEED==1` 记录 `u[0]` 分子、`u[1]` 分母与 `u[6]==1` 有效位（并用原始函数同步预读一次，trace `tbds`）。`tb_bulb_ready()` 要求 `getExposureModeActVal()==4` **且** shutter 分子 `==0xFFFF`（不是 M 档里随便哪个快门都进）。
     - 真机 PASS（用户确认）：
       - M 档非 BULB（1/30 s 和 1.0 s）选择「定时B门」被立即拒绝，无长曝（SD 上 `DSC01312` ET=1/30 s、`DSC01313` ET=1.0 s 是普通测试照）；
       - M+BULB 自定义 30 s，曝光约 12 s 时**第二次全按取消**，提前正常结束：`DSC01314.ARW` EXIF ET=12.0 s、ARW+JPG 成对、无多余帧、菜单正常。

- **景深包围 + 命名在组合包上的回归**：
  - 第一次回归失败是因为定时 B 门测完相机留在 **M+BULB**（「定时B门」虽关，快门还在 BULB）：首帧 `D0101315` ET=0.1 s 后，`D0101316` ET=16.0 s 卡住。原因：DOF 后续自动帧用注入的 BLE S1/S2，在 BULB 快门下不能正常工作。
  - **硬性测试纪律：每次测完定时 B 门，必须把相机切回普通快门速度（如 M+1/60 或 A 档）再测 DOF 包围。**
  - 用户切回普通快门后真机通过：`D01` 组 `D0101318–D0101322`（5 张，ET=0.1 s、约 4 s 间隔），`D02` 组 `D0201323–D0201328`（6 张，用户记不清当时 K 选 2 还是 3，行为正常），随后前缀恢复为 `DSC`；再接着拍 `DSC01329`（ET=1.0 s）、`DSC01330`（10.0 s）、`DSC01331`（45.0 s）定时 B 门全部正常。证明命名/DOF 与定时 B 门可在同一包里协同。

### 2.5 WIFI5G、GOT hook 即时恢复、trace 归档与版本清理（当前真机版本 `e07fa58c`）

- **WIFI5G（`A7_WIFI5G`，`wifi5g.c/.h`）**：
  - 对 `libNetService.so` 的 7 个 GOT 槽挂钩（`Backup_read/write`、`set_go_band`、`get_go_freq_bk`、`is_support_ch`、`rand_select_freq`、`ws_go_start`），安装前核对每个函数入口 16 字节指纹，写后回读校验，失败整体回滚；选项为 `自动(保持原厂) / CH149(5745 MHz) / CH36(5180 MHz)`（详见 `wifi5g.h` 常量，备份 key `0x013e0022`）。
  - 用户已确认集成包里的菜单和定时 B 门正常；**不要表述成已做过 5 GHz 射频连接距离/吞吐测试**，真机确认范围是菜单与功能共存。

- **B 门后 USB MSC→SVC 切不过去的根因与修复**：
  - 过去多次在 B 门测试后拉 trace 失败：MSC→SVC 切换一直 `waiting for USB enumeration` 并掉 USB，相机疑似重启导致 `/tmp/a7r_trace.txt` 被清空。根因是定时 B 门的两个 GOT hook（`libObj` 的 `osal_rcv_msg_tmo` 与 `viewUnified2` 的 `DataService::read`）只在**下一拍**的 `CG_IDLE` 分支摘除，而释放完成后定时器常马上停掉 → hook 留在内存里干扰后续 USB/SVC 状态。
  - 第一版加清理的构建 `b3283a4a…`（211,812 B，SHA1 `b3283a4a5bf743cb28fa3fb55bda37ff5101cfa5`）只在下一拍 idle 清，用户测完 5 s B 门后拉 trace 依然失败。改为在**同一拍** `cg_poll` 转入 `CG_IDLE` 时立即调用 `tb_idle_cleanup()`（同时覆盖 `tb_hook_poll`、菜单 OFF、arm 失败分支）恢复两个 GOT 槽和菜单状态后，得到解决。

- **最终真机通过并部署的整合包 `e07fa58c`（当前相机 active）**：
  - 宏：`A7_LUT_MENU LB_RESIDENT LB_WATCH A7_DOF_SWH DS_ARG1=4 DS_REPS=1u DS_WAIT2_TICKS=0u DS_S1_TICKS=1u A7_WIFI5G A7_BULB14 A7_DOF_CAMNAME A7_TIMED_BULB`。
  - 文件 211,412 B，SHA1 **`e07fa58c56e60ac37e684085c20d308dab47c65d`**，SHA256 **`6d0d56dcffbc195974c214853769340ac247309331a1d0f45aea7eb0de26ce14`**。
  - 相机侧状态：active=`e07fa58c…`、`.prev`=`b3283a4a…`、`.good`=`91a8826d…`（始终未动）、`/usr` 保持 ro；部署日志 `build/v82-minname/deploy-run/deploy_final2.log`，本地备份了部署前版本 `deploy-run/camera-before-b3283a4a…so`。用户确认菜单（含 WIFI5G）与定时 B 门正常。
  - **trace 成功归档**：`build/v82-final/trace_timedbulb_5s_final.txt`（121,324 B）。证据：自定义 5 s `tbpr 766.115` → `tbrr 771.184`（**5.069 s**），`tbrr rrc=0 krc=0`，无 `tbstop`/`tbrelto`；`tbhk`/`tbds` 在布防时安装、下一次布防重新 `tbhk`；同一文件早段还有自定义 10 s（`tbpr 439.999`→`tbrr 450.003`）和固定档 45 s（`508.796`→`553.852`）。更关键：**拍完后 MSC→SVC 一次成功，没有再掉 USB**——实证了“立即摘除 GOT hook”修好了拍后 USB 切换问题。
  - **版本清理已完成**：删除了失败/探针目录 `build/v82-probe-slot2`、`v82-tb-macrocheck`、`v82-timedfix`、`v82-combined`、`v82-repro*`；保留 `build/v82-final`、`build/v82-naming-v4`（干净命名 v4 备份）、`build/v82-offline*`、`build/v82-minname/deploy-run`（历次 `camera-before-*.so` 备份与部署 log）。`deploy_and_verify.py` 与 `verify_v82.ps1` 已指向 `build/v82-final`（注意这导致下面 2.6 的风险）。

### 2.6 离线优化与“第一次按拍普通照片”离线修复（`fab1e3ff`，未部署未真机测）

1. **第一批离线优化（中间产物 `7cf75ae2…`，212,148 B，后被本地覆盖，仅作历史说明）**：
   - ARMED 期间周期校验是否仍在 BULB，不一致或 120 s 未按快门则自动撤销并恢复补丁/hook（`TB_ARM_TIMEOUT_MS=120000`，trace `tbdis`，hook 用 `tb_arm_ok` 缓存判断）。
   - DOF 启动请求处直接读 DataService，若快门是 BULB（`0xffff`）直接拒绝（`dbbulb` trace，当前 `product.c:416`）。
   - trace 防清空/轮转：每次模块运行**首次打开** `/tmp/a7r_trace.txt` 时，若已有大小 `>150000` B，则 unlink 旧 `/tmp/a7r_trace.1.txt` 后 `rename` 成 `.1` 再新开文件（不是每次写都轮转，也不是清空旧证据）；部署脚本同步拉取 `.1`。
   - 这批功能通过离线 Python/C11、宿主与 ARM QEMU gate 测试，但用户表示“懒得真机测试了”，未部署。
2. **用户在当前真机 `e07fa58c` 上报告的新 bug**：定时 B 门第一次按快门有时拍成普通照片；稍等再按第二次才进入正常定时 B 门。
3. **诊断与离线修复 `fab1e3ff`**（当前本地 `build/v82-final/liba7r_menu_product_v21.so`）：
   - 推断根因：按下触发时 `cg_press` 又调 `tb_bulb_ready()`，它再去读 DataService 的 `valid`/`num`；若这一瞬间 DataService 读数瞬时抖动无效/非 BULB，门控会直接退回 `CG_IDLE` 并把 S2_OFF 补丁恢复，而物理 S2 仍被固件原生按住/松开 → 最终成为一次普通曝光。
   - 修复内容（均已在源码与 `fab1e3ff` 中，离线测试 PASS）：
     - `tb_bulb_ready()` 只在 `CG_IDLE` 严格查 `valid && num==0xFFFF`；`CG_ARMED` 信任布防缓存 `tb_arm_ok`（避免触发瞬间读数抖动误撤销）。
     - `ARMED` 下 `tb_armed_valid()` 不一致需连续 **3 拍**（约 300 ms）才判定失效并 `tbdis`（`tb_bad_ticks`）。
     - `CG_ARMED` 期间 hook **吞掉 S2 松开消息**（快速按下即松手也不会变成一张普通照片）；按下开始时间 `tb_start_ms` 在 hook 收到真实按下时记录，`tb_tick` 启动曝光后用它回填 `gate.started`，计时从物理按下算起。
     - 自定义秒数在已布防状态（`tb_opt_saved==TB_OPT_CUSTOM && gate.state==CG_ARMED`）下修改时自动重布防（`tb_menu_set(TB_OPT_CUSTOM)`）。
   - 产物参数：212,724 B，SHA1 `fab1e3ff76274e33148cfe076529d3e56beff6e2`，SHA256 `3a19ceaef74d4d1b48e11dca9e7ff2c9fd30b231488016d3b4f99ea98eb5a0ba`。
   - **状态：未部署、未真机验证**；用户当前仍在运行真机上的 `e07fa58c`。Codex 接手仿真工作**不要**为了跑定时 B 门测试顺手把这份 `.so` 装到相机上；若未来用户授权真机验证，再单独确认部署方案。

### 2.7 版本台账速查（防拿错文件）

> 已按字节数+SHA1 扫描过本地 `build/`、`backups/` 下所有 `.so`；下表“本地备份”均指扫描确认实际存在的文件。

| 版本 | 大小 | SHA1 | 位置与性质 |
| --- | --- | --- | --- |
| 当前真机 active（已验证整合版） | 211,412 B | `e07fa58c56e60ac37e684085c20d308dab47c65d` | **只在相机 active 有该副本**（本地未发现独立 `.so`）；本地 `build/v82-final` 已被离线版覆盖 |
| 相机 `.prev`（整合第一版，无即时 hook 清理） | 211,812 B | `b3283a4a5bf743cb28fa3fb55bda37ff5101cfa5` | 相机 `.prev`；本地副本 `build/v82-minname/deploy-run/camera-before-b3283a4a5bf7.so` |
| 相机 `.good` | — | `91a8826d273274cae7026530df0ee67ce2b0b45b` | 在相机 `.good`，全程未动 |
| 真机通过：真 BULB 判定 + 12 s 取消（未含 WIFI5G） | 203,268 B | `c5c62f4a4bca14c5f6fbe21249d7fa8ae3567fcd` | 本地备份 `build/v82-minname/deploy-run/camera-before-c5c62f4a4bca.so` |
| 真机通过：物理键释放修菜单锁（仅 M 档判定） | 202,724 B | `f772bc0b19a0c5a5c0b23c449bb220c06ba6e655` | 本地备份 `build/v82-minname/deploy-run/camera-before-f772bc0b19a0.so` |
| 干净命名 v4（可回退基线，真机验证） | 196,392 B | `70ab3c72b0351011b86d5eec8879990977e48608` | `build/v82-naming-v4/liba7r_menu_product_v21.so`（另有 `deploy-run/camera-before-70ab3c72b035.so`） |
| 命名 v3（可回退参考） | 195,944 B | `12fe1e025e3543e417c05a0ebc1d26b708ae73ef` | `build/v82-minname/liba7r_menu_product_v21.so`（另有 `deploy-run/camera-before-12fe1e025e35.so`） |
| 本地当前 `build/v82-final` | 212,724 B | `fab1e3ff76274e33148cfe076529d3e56beff6e2` | **离线未部署未真机验证**，`deploy_and_verify.py` 当前指向它 |
| 封存 v7.1 测试包 | 263,528 B | — | `backups/v71-test1-abba41ce1a44.zip`，不要覆盖 |

### 2.8 USB / SVC / 真机验证纪律（血泪教训，Codex 若接触真机必须遵守）

- 虽然本次任务完全不需要真机，但如果后续确需连相机：
  - `winusb_backend.open_camera` 不会复位端点；用 `build/v82-minname/svc_client.py`（每次新句柄对全部端点 `WinUsb_ResetPipe` + 完整 `SonySenserAuthDevice` 认证后再用 `Senser`）。
  - **不要在一次验证后反复 `term_off`（SVC→MSC 重新枚举）再切回 SVC**，也不要一连接失败就反复尝试 MSC↔SVC 切换、叫用户拔插或重启相机。之前的多次“USB 掉了”实际是我们的切换序列造成的，相机本身一直正常开着；用户反复重启反而清空 `/tmp` trace。
  - `close_clean`/`term_off` 正常可让 SVC 在约 4–8 s 回到 MSC，但**会话中途 `term_off` 会断开 SVC 管道（err 433）**。当前 `svc_client.py` 已改为宽松 SVC 认证、优先直接跑命令、close 保持 SVC。默认验证优先走 **SD 卡拔下来用 PC 读卡器读取**（零相机 USB 接触）。
  - 不要在相机 shell 中随便 `dlopen` 动态链接临时探针 ELF：一次段错误会进 Sony `em` 异常监控并重启整机。
  - 部署必须原子替换并保持 `.prev` 回滚链与 `/usr` 只读，`/usr` 写操作完成后确认 ro。

## 3. 关键背景：相机与固件身份

- 真机型号：**Sony ILCE-7RM3（A7R III，不是 A7M3）FW 3.10**。
- `inputs-a7m3/av-cam.bin` 与本地 R3 3.10 固件 `unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha3_unpacked/av-cam.bin` SHA256 相同（`35e3ff3f…`）；`input.ko` 也一致（`fbb77849…`）。即 `inputs-a7m3` 名字是 a7m3，实际固件就是 R3 3.10。
- 借用的是 `sony-a7m3` / `sony_a6400.c` QEMU 机器模型（QEMU 11.1.3），并非 R3 原生模型。
- `qemu-a7rm3a` 是 **R3A（ILCE-7RM3A 换屏改款）** 的模型，固件分支不同，R3 不能混刷 R3A；公开 `qemu-a7rm3a` 直接喂 R3 3.10 固件已经试过，结果黑屏 + `AL_SDHCI_EMMC wait_cmd_done`，不直接可用。当前主路线仍是 `sony-a7m3` 借用模型。

## 4. 本次重大突破：R3 3.10 在借用模型上已经可以静态拍摄并落卡

### 4.1 根因（实测证实）

之前长期 `spc` 不触发拍摄、CAIF 0 次、黑屏误判为管线死锁等结论需要修正：

1. `ilce_7m3` 配方没有默认 `SHUTTER_EDGE_IRQ=1`（`ilce_7c` / `ilce_7rm4a` 有）。快门 GPIO IRQ 是短脉冲，未按边沿锁存时在 av-cam 处理前丢失。开 `shutter-edge-irq=on` 后，`sendkey spc` 会产生完整 CAIF：
   ```
   cxd90045.caif: s2req 0->1 -> enqueue (3,0)+(3,2)+(3,10)
   cxd90045.caif: exp_ready[0] 0->1
   cxd90045.caif: s2req 1->0 (CAP_REQ_CLR)
   cxd90045.caif: read_start[0] 0->1 -> pulse frames_split
   ```
2. 配方默认 `ULOGIO=""`，未把 `ulogio.bin` 放入 `/setting/ulogio.bin`。`run-a7r3.sh` 源码注释明确指出缺它会导致 `osal_ulogio.ko` 失败、av-cam 日志池耗尽并在 `vpool_alloc` 阻塞。本地可用文件：`/home/a7r3/emu/camfiles/ulogio.bin`（3,640 B）。
3. 测试 harness 方面：拍摄期间若保持串口 socket 连接且不读取，部分运行会停在 `s2req` 或 `exp_ready` 后，迟迟不写卡。可靠的成功运行在拍摄期间**不连接串口**（可用串口读完诊断后先断开，再按键）。另外过早按键（如启动后 26–41 s wall）也不稳定；可靠验证是在启动约 150 s wall 后按 `spc`。

### 4.2 已修改的文件（WSL）

`/home/a7r3/prism-research/emulators/qemu-a6400/run-a7r3.sh`
- 备份：`/home/a7r3/prism-research/emulators/qemu-a6400/run-a7r3.sh.bak_shutter`
- 在 `ilce_7m3)` 配方块加入：
  - `SHUTTER_EDGE_IRQ=1` 默认
  - `STILL_CAPTURE`, `ZMA1_STARTUP`, `ZMA1_JPEG_FILL`, `ZMA1_JPEG_DECODE`, `CAIF_CAPTURE_SYNC` 默认 `1`
  - `RECIPE_ARGS+=(-global cxd90045-campig.iif1-model=on)`
  - 如果 `$HOME/emu/camfiles/ulogio.bin` 存在，默认 `ULOGIO=$HOME/emu/camfiles/ulogio.bin`

### 4.3 静态拍摄验证证据

干净验证脚本（Windows 与 WSL 各有一份）：
- Windows：`C:\Antigravity document\a7r3_fw_v310\build\test_edge_noserial.py`
- WSL：`/home/a7r3/emu/test_edge_noserial.py`

运行：`wsl -d Ubuntu -u a7r3 -- bash -lc 'cd /home/a7r3/emu && python3 test_edge_noserial.py'`

该脚本只用配方默认项（不额外传 still/edge/ULOGIO 环境变量），输入包 `inputs-v82p2k1797954375`，镜头 `EMOUNT_LENS=fe50f18`，`PCIE_CARD_READER=0`，卡镜像复制自 `/home/a7r3/emu/run-fx241/card.img`；不连接串口；启动约 151 s 后发 `sendkey spc 100` 并关闭 HMP；轮询卡 FAT 目录。

最新一次干净运行：
- 目录：`/home/a7r3/emu/run-edgenos`
- 卡镜像：`/home/a7r3/emu/run-edgenos/card.img`
- `unimp.log` 含完整 4 个 CAIF 里程碑（`s2req` / `exp_ready` / `CAP_REQ_CLR` / `read_start`）
- 约 233 s wall（按下后约 82 s）卡上出现 `DCIM/100MSDCF/DSC00001.JPG`

校验命令（WSL）：
```bash
mdir -i /home/a7r3/emu/run-edgenos/card.img@@1048576 ::/DCIM/100MSDCF
mcopy -i /home/a7r3/emu/run-edgenos/card.img@@1048576 ::/DCIM/100MSDCF/DSC00001.JPG /tmp/cap.jpg
file /tmp/cap.jpg
```
之前 `run-edgeirq2/cap.jpg` 的 `file` 输出为：JPEG Exif、manufacturer `SONY`、model `ILCE-7RM3`、7952x5304、1,212,416 B。

### 4.4 QEMU 源码状态

`/home/a7r3/sony-a6400-qemu-11.1.3/hw/arm/sony_a6400.c` 已与干净备份 `/home/a7r3/sony_a6400.c.bak_dbg` 比对一致（无临时调试改动残留），并已重编：
```bash
cd /home/a7r3/sony-a6400-qemu-11.1.3 && ninja -C build qemu-system-arm
```
如后续改模型做 BULB/模式拨盘测试，请自行另存干净备份，实验后恢复或保持清晰可审计改动。

## 5. 目录与工具路径索引

- Windows 仓库：`C:\Antigravity document\a7r3_fw_v310`
- WSL 路径 `/home/a7r3/a7r3proj` 指向上述同一仓库（`readlink -f` = `/mnt/c/Antigravity document/a7r3_fw_v310`）。
- QEMU 模型源码：`/home/a7r3/sony-a6400-qemu-11.1.3`
- QEMU 运行脚本：`/home/a7r3/prism-research/emulators/qemu-a6400/run-a7r3.sh`
- 输入包（R3 3.10 packaged，无我们模块）：`/home/a7r3/emu/inputs-a7m3`
- 输入包（带旧 slot2-priority 探针模块，静态拍摄验证用它）：`/home/a7r3/emu/inputs-v82p2k1797954375`
  - 内含 `INSTALLED.txt` / `debugfs.cmds`，显示 `/lib/liba7r_menu_product_v21.so` 被替换成了 `v82p2k1797954375.so`。
- 输入打包工具：`/home/a7r3/prism-research/tools/research/qemu_packaged_inputs.py`
- HMP / 截图 Python 工具：`/home/a7r3/a7r3proj/tools/emu/emu_ui.py`（其中 `hmp(run, cmds)` 每次重开 socket；`screendump` 建议输出 `.ppm` 再转 PNG，因为 QEMU 无 libpng）
- 解包后的 R3 3.10 rootfs libs（用于交叉链接）：`unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha7_unpacked`
- Zig：`tools/zig/zig-x86_64-windows-0.17.1/zig.exe`（Windows 仓库下）

## 6. 定时 B 门代码事实（构建/调试入口）

### 6.1 源码位置

- 主逻辑：`src/v82/menu-ui/product.c`（约 559–925 行、菜单 set 约 1245–1256 行）
- 选项表解析：`src/v82/menu-ui/timed_bulb.c`、`timed_bulb.h`
- 状态机：`src/v82/menu-ui/capture_gate.c`、`capture_gate.h`
- 宿主测试：`src/v82/tests/test_timed_bulb.c`、`run_all_tests.py`（宿主测试已过，但不能替代 guest 内按键/模式/曝光链验证）

### 6.2 关键常量/符号（针对 R3 3.10）

```c
TB_KEY_S2               = 0x00a7u
TB_KEY_S1               = 0x01f1u
TB_KEY_PASS_TAG         = 0x5a3e0001u
TB_QID_INPUT            = 0x007a0020u   /* InfraInput 输入队列 */
TB_QID_RTOS_REL         = 0x00040193u   /* 向 RTOS 发 s2_off 包队列 */
TB_GOT_RCV              = 0x0121c8c0u   /* libObj.so GOT: osal_rcv_msg_tmo */
TB_GOT_FREE             = 0x0121c7a8u   /* libObj.so GOT: osal_free_msg */
TB_VU2_DS_READ_GOT      = 0x008cb978u   /* vu2 模块 DataService::read GOT */
TB_DM_SHUTTER_SPEED     = 1
TB_SHUTTER_BULB         = 0xffffu       /* DataService shutter u16[0] */
TB_S2_OFF_PA            = 0x038d1b94u   /* 原 0xb9bc -> patch 0xe017 */
TB_S2_ON_PA             = 0x038d1c36u   /* 原 0xb328 */
TB_ARM_TIMEOUT_MS       = 120000u
```

已额外核实：模拟器使用的 `/home/a7r3/emu/inputs-a7m3/av-cam.bin` 内，对应文件偏移处确实为预期原字节：
- PA `0x038d1b94`（按 QEMU loader 加载基址 `0x035C6000` 换算文件偏移 `0x30bb94`）读半字 = `0xb9bc`
- PA `0x038d1c36`（文件偏移 `0x30bc36`）读半字 = `0xb328`
因此 `tb_patch_apply` 的“原值校验”在 av-cam 镜像字节层面是匹配的。仍需在 guest 中确认 `/dev/mem` 对该物理地址读写确实作用到正在执行的代码（先在 P 模式做单次写后恢复，别留脏内存）。

重要符号解析（`tb_resolve()`）：
- `tb_expmode`：`dlsym(0, "_ZN33CmnViewModelWrpCameraExposureMode21getExposureModeActValEv")`，fallback `vu2 + 0x3a0af1`
- `tb_capst`：`dlsym(0, "_ZN28CmnViewModelWrpStlRecCapture13captureStatusEv")`，fallback `vu2 + 0x3ce6e1`
- `tb_stop_cap`：`dlsym(0, "_ZN28CmnViewModelWrpStlRecCapture11stopCaptureEi")`，fallback `vu2 + 0x3ce579`

### 6.3 触发与模式门控逻辑（为什么普通拍摄通了还不能直接测定时 B 门）

`tb_bulb_ready()` 要求：
1. `tb_expmode()` 等于 **4**（M/BULB 曝光模式）
2. `gate.state == CG_IDLE` 或 `CG_ARMED`（且 `tb_arm_ok` 未满条件）时，DataService `shutter` 的 `u16[0] == 0xffff`、`u16[6] == 1`（valid）

`tb_menu_set` 在用户选择定时 B 门时**不会先查 BULB 才装补丁**：它先装 GOT hook、打 `/dev/mem` S2_OFF 补丁，再调用 `cg_arm`。但 `cg_arm`（`capture_gate.c`）内部会调用 `o->bulb_ready()`，要求返回 `1` 才进入 `CG_ARMED`。
所以：
- 在当前 P 模式直接选菜单，`tb_bulb_ready()` 返回 0，`cg_arm` 立即返回 `DN_STATE`（enum 值 `2`）；`tb_menu_set` 随即调用 `tb_idle_cleanup()` 恢复补丁/摘 hook/复位菜单值，并写 trace `tbe`（参数含 `0x300`/`0x301` 或 `rc`），菜单值回到 `关`。**预期 trace 是 `tbe`（rc=2），不是 `tbdis`**；成功补丁不会产生 `tbpt`，只有补丁失败才写 `tbpt`。
- `tbdis` 只在已经成功进入 `CG_ARMED`（当时通过 BULB ready）之后，因 `tb_arm_ok==0`、`TB_ARM_TIMEOUT_MS` 120 s 到期，或 `tb_armed_valid()` 连续 3 次失败（如中途切走 BULB）时触发，随后 `tb_idle_cleanup()`。

`tb_osal_rcv_hook` 只处理 `qid & 0x00ffffff == 0x007a0020` 且 `msg[3] != TB_KEY_PASS_TAG` 的消息（gate state enum：`CG_IDLE=0, CG_DOF=1, CG_ARMED=2, CG_EXPOSING=3, CG_RELEASING=4`）：
- `msg[0]==0x00a7`（S2，`msg[2]` 非零=按下）：
  - `CG_IDLE`：不处理，原样放行给固件；
  - `CG_ARMED`：若 `!tb_arm_ok` 吞掉；若 `st==1`（按下）记录 `tb_start_ms`、`tb_start_evt` 并**放行**给固件开始曝光；若 `st==0`（松开）吞掉；
  - `CG_EXPOSING`：按下时置 `tb_cancel_evt` 并吞掉（用于取消）；松开吞掉；
  - `CG_RELEASING`：吞掉。
- 另：`msg[0]==0x01f1`（S1）且 `msg[2]==0`（松开）在 `CG_EXPOSING` 时记 `tb_swallowed_s1` 并吞掉，释放时若吞过会补发一个 S1=0 给固件。
- 注意：`tb_key_state()` 发送的消息带 `TB_KEY_PASS_TAG`，**故意不被自身 hook 拦截**；用它直接发测试按键不会验证 hook 的拦截分支。要测拦截，要么从模型/固件物理输入路径投递，要么测试探针另外发不带 tag 的消息到 `TB_QID_INPUT`（并评估是否会重复触发固件自身处理）。

### 6.4 trace 位置与关键 tag

trace 写到 guest 内的 `/tmp/a7r_trace.txt`（超限时 rename 到 `/tmp/a7r_trace.1.txt`）。
可用串口 BusyBox shell 读取（拍完或断串口前读；若拍摄期间要保持串口读，需确认没有反过来卡住管线）：
```sh
grep -E 'tbm|tbe|tbhk|tbpt|tbsym|tbds|tbpr|tbrr|tbdis|tbcancel|tbstop|tbrelto' /tmp/a7r_trace.txt
```
关键 tag：
- `tbhk`：GOT hook 安装（`libObj` base、原 `osal_rcv_msg_tmo`、新函数指针）
- `tbpt`：补丁读/写失败时才记录（成功时通常**没有** `tbpt`）：a=0 表示 `/dev/mem` 读写失败，a=1/2 原值不匹配，a=3/5 回读不一致
- `tbsym` / `tbds`：符号和 DataService hook 信息
- `tbm`：菜单设定结果（option、最终 `gate.state`、秒数）
- `tbe`：布防失败原因（`b=0x300` hook 安装失败、`b=0x301` 补丁失败、`b=2` 即 `cg_arm` 返回 `DN_STATE` 的 BULB ready 不通过）
- `tbpr`：`cg_press`（开始曝光请求）
- `tbrr`：释放（`tb_release_raw` rc、`tb_key_state` rc、时间戳 ms）
- `tbdis`：布防被取消/超时（参数含持续 ms、`tb_ds_num`、`tb_ds_valid`）
- `tbcancel`：曝光中收到 S2 再次按下做取消
- `tbrelto`：release 超时（理想不应出现）
- 参考真机通过记录：`build/v82-final/trace_timedbulb_5s_final.txt`（`tbpr 766.115` → `tbrr 771.184`，间隔 5.069 s，raw UIPC rc=0、key rc=0，无 `tbstop`/`tbrelto`）。

## 7. 已知的模型按键 / 输入事实（避免重复试错）

模型侧（`sony_a6400.c`）：
- `sony_a6400_shutter_key`：
  - `Q_KEY_CODE_SPC`：设置 `sony_a6400_shutter_full=down`；down 时拉低 S1(P0.1) 与 S2(P1.5)，up 时先释放 S2、再按 full/half 状态释放 S1。
  - `Q_KEY_CODE_S`：S1 半按（只影响 half 状态）。
  - `Q_KEY_CODE_H`：在 `is_a7c == false`（A7R III）下 **完全无效**（早期用 `h` 当 keepalive 实际一个有效键都没发）。
- `m`：设置 front `BIT(2)`（前拨盘/自定义键锁存，不是模式拨盘）；在 UI 测试中可用于打开我们 v7 菜单（此前记忆确认 `m` opens v7 menu）。
- 数字键 `1..0` 切换 mode dial 只在 `is_a7c` 下生效，所以 R3 在模型里按数字键不会换模式。
- 模式拨盘状态：UI 一直停在 `P`，显示 `F--`、`MF`、快门 `30"`/`8"` 等。

guest 内事实（通过串口 BusyBox shell 查过，`/proc` 均可访问）：
- `/proc/interrupts` 有 `liro-122` 与 `liro-142`（无 132/134）；模型 P0.1/P1.5 拉低能触发它们，`spc` 后计数增加。
- 按住 S1 时 P0RDATA `0x2c8e -> 0x2c8c`、P1RDATA 下降；`sendkey spc 100` 后 2 s 内两线仍低，约 7 s 后恢复高。原因：HMP `sendkey` 的 hold/keyup 走 `QEMU_CLOCK_VIRTUAL`（`ui/input.c` 的 `qmp_send_key` → `kbd_queue` delay），在 `-icount shift=0,sleep=on` 下 100 ms 虚拟时间对应数秒 wall。
- **尚未验证的关键点**：物理 `spc` 能直接触发 av-cam CAIF 拍摄，但我们的定时 B 门 hook 听的是 **Linux UI InfraInput 队列 `0x007a0020` 上的 `0x00a7`/`0x01f1` 消息**。`input.ko` 的 `/proc/udm/input table` 里没有 S1/S2，物理快门在模型里主要走 GPIO IRQ → av-cam。因此**必须在 guest 里确认按 `spc` 时队列 `0x007a0020` 到底有没有 `0x00a7` 按下/松开消息**。这是比模式拨盘更前置的未知数。

R3 `/proc/udm/input table`（完整 dump 在 `/home/a7r3/emu/run-inputinfo/proc_input.txt`）：
- ADC KeyConfig 候选拨盘项（未验证哪个是模式拨盘）：
  - `port:12-0`（0x12），`key: 70d2-9` 到 `70d2-0` 共 10 档，`adc ref:0120`
  - `port:13-0`（0x13），`key: 70d3-8009` 到 `70d3-0` 共 10 档，`adc ref:012a`
  - 另有 `port:c-0`、`d-0`、`f-0`、`10-0`（`7025-x`）、`11-0`（`7025-x`）等键位
- GPIO KeyConfig 只有：P0.10 (`0x1f0`)、P1.1 (`0x70ef`)、P9.16 (`0x47/0x4d`)、P9.22 (`0x4c/0x4b`)。
- `FRONT(CA)`：`port:6000-0` key `0x2`、`6000-1` `0x1f7`、`6000-2` `0x1ab`、`6000-5` `0x70d5`、`6000-9` `0x7094`。
- `echo adc > /proc/udm/input` 打印的 ADC UIPC 当前只有 Ch0（全 FFFF）/Ch1（全 03FF，Port0..11）。
- `libObj.so` 中有 `InputService::callback_mode_dial`（符号 `_ZN12InputService18callback_mode_dialEiP16_InfraInputEvent`），可用于反汇编追踪模式拨盘事件来自哪个 key/参数。

之前尝试过：a7c ADC ch4/5 注入 + HMP 按 `5`，UI 仍为 `P` 不变；伴随 GPIO P0.11/P0.13、S1→S2 50 ms 延时均不能改变当时无 edge IRQ 状态下的结果。这些尝试的 QEMU 源码改动都已还原。

## 8. 建议 Codex 的推进顺序（先探明物理输入链，再决定模型 vs 探针）

### 第 1 步：做一个 VM-only 输入/hook 自检探针（不改行为，只加 trace）

从当前源码构建一份测试 `.so`（构建到独立目录，不要覆盖 `build/v82-final`）：
- 编译宏沿用真机构建：
  ```
  A7_LUT_MENU LB_RESIDENT LB_WATCH A7_DOF_SWH DS_ARG1=4 DS_REPS=1u DS_WAIT2_TICKS=0u DS_S1_TICKS=1u
  A7_WIFI5G A7_BULB14 A7_DOF_CAMNAME A7_TIMED_BULB
  ```
- 加 `#ifdef A7_VM_TB_PROBE`（测试构建 `--define A7_VM_TB_PROBE`）：
  1. 在 `tb_osal_rcv_hook` 内，`qid & 0xffffff == TB_QID_INPUT` 且原始消息被接收时，用新的 trace tag（避免被 per-tag rate limit 淹没，或每次唯一参数）记录 `msg[0]`、`msg[2]`、`gate.state`，观察 `s`、`spc` 按下/松开到底产生什么 `w[0]`。
  2. 在菜单里选一次“定时B门”后，记录 `tbm` / `tbe` / `tbhk` / `tbpt` / `tbsym` / `tbds`，验证 guest 内 `libObj` GOT、`/dev/mem` S2_OFF 地址读写和符号解析是否工作（P 模式下预期 `cg_arm` 返回 `DN_STATE`，trace 出现 `tbe` b=`0x2`，菜单回到关，补丁被恢复，属预期）。
  3. 如果方便，把 slot2 优先级保持下来（见第 9 节，否则换干净模块后可能丢卡槽2优先）。

把这份探针打包进 `inputs-vm-tb-probe`（参考第 9 节），启动时拍摄期间不要保持串口连接；按键用同一个 HMP 连接或稳健发送，动作间隔留足（虚拟时间下 keyup 会延迟数秒 wall）。期望产物：一段 trace + 确认物理 `spc` 是否向 `0x007a0020` 投递 `0x00a7`。

### 第 2 步 A（优先尝试的高保真路线）：在模型中让 R3 进入 M/BULB，并让 DataService 读到 0xFFFF

目标状态：
- UI 离开 `P` 进入 `M`（`getExposureModeActVal()==4`）
- 快门速度进入 BULB（DataService `shutter` 读出 `0xffff`）

可探索点：
- 根据 `input.ko` 反汇编或 `InputService::callback_mode_dial` 调用链，确认模式拨盘事件来自 `0x70d2/0x70d3` 还是其他 ADC/UIPC 源。
- 在 `sony_a6400.c` 增加 VM 测试用输入注入（如新增 machine 属性或 HMP/QMP 命令直接驱动对应 ADC channel / UIPC 帧 / InfraInput 消息），使 R3 的 mode dial 接收器看到档位变化。不要改 `camera-model=ilce_7m3` 布尔让它冒充 `is_a7c`（可能改变其他 R3 路径）。
- 在 `M` 档基础上模拟拨轮/快门速度到 BULB，或定位模型子微 UIPC 中快门速度拨盘 TLV（`sony_a6400_submicro_*` 区域在 `sony_a6400.c` ~7289–7870）。
- 验收：不用探针改业务判断，guest 中 `tb_expmode()==4` 且 `tb_ds_num==0xffff`，菜单定时 B 门保持 armed 不 `tbdis`；物理 `spc` 进入曝光、`tbpr` 到 `tbrr` 符合设定秒数、卡上生成照片，松手不会提前结束。

### 第 2 步 B（务实后备路线）：VM-only 探针覆盖模式/快门 ready 检查，验证我们的触发/钩子/计时/释放逻辑

如果模型把固件切进真正 BULB 成本过高，可在 `#ifdef A7_VM_TB_PROBE` 下：
- 让 `tb_bulb_ready` / `tb_armed_valid` 接受测试模式，或让 `tb_expmode` / `tb_ds_num` 在测试构建中返回模拟的 4 / `0xffff`。
- 明确记录这是“逻辑链验证”，不是真 BULB 光学曝光验证：P 模式下固件本身会按普通曝光时序走，即使 `S2_OFF` 打补丁也不能等价于真 BULB 曝光；但若 `S2_OFF` 补丁在该路径确实阻止自动结束，也可以观察能否用释放流程正常收片。
- 可以用独立测试菜单/探针入口直接测试：hook 对不带 PASS_TAG 的 `0x00a7` 消息拦截、第一次按下是否产生非预期普通拍摄、cancel 路径、`tbrelto`/`tbstop` 兜底等。
- 对 `/dev/mem` S2_OFF 补丁一定要确认原字节恢复，QEMU 进程退出即释放 overlay/内存，不要用同一份修改过的物理 RAM 状态做真机镜像。

## 9. 构建与替换进模拟器输入包的具体做法

### 9.1 构建 UI `.so`

`src/v82/scripts/verify_v82.ps1` 里是真机构建命令，但它写 `build/v82-final` 并跑全套测试；建议用下面命令构建到独立目录（在 Windows PowerShell 于仓库根执行）：

```powershell
.\.venv\Scripts\python.exe src/v82/scripts/build_ui_artifacts.py `
  --fw-root unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha7_unpacked `
  --zig tools/zig/zig-x86_64-windows-0.17.1/zig.exe `
  --out-dir build/v82-vm-tb-probe `
  --define A7_LUT_MENU --define LB_RESIDENT --define LB_WATCH `
  --define A7_DOF_SWH --define DS_ARG1=4 --define DS_REPS=1u `
  --define DS_WAIT2_TICKS=0u --define DS_S1_TICKS=1u `
  --define A7_WIFI5G --define A7_BULB14 --define A7_DOF_CAMNAME `
  --define A7_TIMED_BULB `
  --define A7_VM_TB_PROBE
```

产物 `build/v82-vm-tb-probe/liba7r_menu_product_v21.so`（跨编脚本会自动做 `DT_RELCOUNT=0` 和导出审计）。WSL 可直接从 `/mnt/c/Antigravity document/a7r3_fw_v310/build/v82-vm-tb-probe/` 取；先把 `.so` 拷到 WSL 无空格路径（如 `~/emu/probe_module/vm_tb_probe.so`）再跑 `debugfs`（`debugfs` 的路径参数会被空格拆断）。

### 9.2 替换 eMMC 中的 `/lib/liba7r_menu_product_v21.so`

`inputs-v82p2k1797954375/emmc.img` 内 `nflasha7`（rootfs ext 分区，8 MiB）在文件中的绝对偏移已验证为 **172 MiB**（`8 MiB user area offset + 171966464 = 180355072` bytes；该区 +1080 处 ext magic 为 `53ef`）。

安全做法（在新的输入目录副本上操作，不覆盖原输入包）：
```bash
# 在 WSL 里，用 --reflink=auto 加速 2GB 镜像复制；manifest body 保持 ilce_7m3
cp -a --reflink=auto /home/a7r3/emu/inputs-v82p2k1797954375 /home/a7r3/emu/inputs-vm-tb-probe

cd /home/a7r3/emu/inputs-vm-tb-probe
dd if=emmc.img of=nflasha7.part bs=1M skip=172 count=8 status=none
cat > /tmp/dbg.cmds <<EOF
rm /lib/liba7r_menu_product_v21.so
write /home/a7r3/emu/probe_module/vm_tb_probe.so /lib/liba7r_menu_product_v21.so
sif /lib/liba7r_menu_product_v21.so mode 0100555
EOF
debugfs -w -f /tmp/dbg.cmds nflasha7.part
# 确认文件已写回
dd if=nflasha7.part of=emmc.img bs=1M seek=172 count=8 conv=notrunc status=none
rm nflasha7.part
```

注意 `inputs-v82p2k1797954375` 的旧模块带有把“优先卡槽”设为插槽 2 的逻辑（真实卡 `a6400-sd` 在 UI 是插槽 2）。新替换的模块如果没有这个逻辑，可能又回到默认插槽 1 优先，导致卡识别/写卡差异：
- 方式一：VM 测试构建也加 `--define A7_V82_PROBE --define A7_V82_PROBE_SLOT=1`（如果探针代码依赖 slot 参数；自行确认 `product.c` 中 `v82_probe_tick` 行为），或在自己的 `A7_VM_TB_PROBE` 初始化里做同样 `pm_set(197, 1)`；
- 方式二：先跑起来看卡徽标/截图，确认卡已挂载再按快门。探针宏构建严禁部署真机。

## 10. 操作坑点速查

1. **WSL 调用与 shell 展开**：Git Bash 调 `wsl.exe ... bash -lc '...'` 时 `$var`、`$HOME` 等有时会被外层或参数拼接提前展开/吞掉（本次写脚本时就出现过 `$v` 变空）。写复杂 shell/python 脚本优先用 `Write` 生成 `.py`/`.sh` 文件，再 `cp` 到 WSL 无空格路径执行。
2. **HMP 连接**：快速连续重连 `hmp.sock` 有时命令已发出但收不到预期 `(qemu) ` 提示，或新连接卡在 backlog。建议用单一连接，命令之间留间隔，关闭后稍等再重连；`emu_ui.hmp` 每次开新 socket，多命令批次可用 `["sendkey s 100", "sleep 0.6", "sendkey spc 100"]`，但若超时不能直接断定按键没送到（以 `/proc/interrupts` 或 CAIF 日志为准）。
3. **虚拟时间与按键保持**：`sendkey spc 100` 的 keyup 在 QEMU virtual clock 下可能数秒 wall 后才到；连续太快发 `spc` 会造成按键重叠/队列堆积。按一次后至少等 5–10 s 观察。
4. **截图**：`screendump file.ppm`（不要 `-f png`，该 QEMU 无 libpng），再用 Python 或 `emu_ui.png()` 转 PNG；长时间无操作黑屏可能是 APO 屏幕休眠，不是拍摄卡死。
5. **卡镜像格式与 FAT 偏移**：`card.img` 是 MBR，分区 1 偏移 `2048*512 = 1048576`（`@@1048576` 用于 `mdir`/`mcopy`）。`sdcard_write_block` trace 不能单独证明 SD 落盘（`sd.c` 同时服务 eMMC）；以 `mdir` / 卡文件变化为准。
6. **不要混用未验证构建到真机**：`build/v82-final` 本地当前为离线 `fab1e3ff`（非真机 `e07fa58c`），所有 probe/VM override 构建一律只能用于 QEMU。
7. **真机当前状态**：用户此前表示懒得反复真机测试；本次任务全程不需要相机 USB、不需要给用户刷机。不要主动请求 USB/插卡，除非真机阶段用户明确要求。

## 11. 本次产生的主要临时实验文件（均在 Windows `build/` 或 WSL `~/emu/`，非产品代码）

Windows `build/` 下：
- `test_edge_noserial.py`：**最终成功验证脚本**（配方默认、不连串口、151 s 按 `spc`、落卡成功）。
- `test_edge_irq.py`（首次 edge IRQ 验证脚本，WSL `~/emu/run-edgeirq2` 留有首张成功 `cap.jpg`）。
- `test_edge_default.py`、`test_edge_s1s2.py`、`test_edge_timing.py`、`test_edge_hmp.py`、`test_edge_diag.py`、`test_edge_multi.py`、`test_edge_combo.py`、`test_edge_uptime.py`、`test_key_release.py`：排障过程脚本，部分卡因串口未读取/时机/按键队列原因停在部分 CAIF 阶段，不代表固件或模型不支持；请优先参考 `test_edge_noserial.py` 的成功配方与条件。

WSL `~/emu/` 下对应目录：`run-edgenos`（最新干净落卡验证）、`run-edgeirq2`（含首张提取出的 `cap.jpg`）、`run-inputinfo`（R3 `/proc/udm/input` 完整 dump 在 `proc_input.txt`）。
