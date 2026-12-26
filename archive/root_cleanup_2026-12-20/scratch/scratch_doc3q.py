# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3q. 第十七轮（2026-12-09 04:00）—— 触控常驻已确认；FFC 桥的契约摸清，F910 侧车读不到运行时

### 已确认
- 冷启动后 `tl.stage=5 (TL_ENTRY_RETURNED)`、`entry_result=0x0`、`known_core=1`、`/proc/<im>/maps` 里 `a7r_touch` 7 段 → **触控运行时常驻、入口成功返回**；
- 我们的页面用 `libproBC` op6 打开正常（`calls=1 live=1 opens=1 active=1`）。

### FFC 桥（触摸→View 0xFFC）的契约（读 `ffc_runtime_native.inc` / `ffc_adapter.h`）
1. `FFC_ACCEPTED_BYTES 70160u` / `FFC_ACCEPTED_SHA256 "3aa925…20d7"` —— 但**这两个宏实际没被引用**（只定义），真正生效的是 `verified_mp_current()→verified_current(4)`：用准备阶段校验时记下的 **inode/stat ticket** 判断"我们的模块没被换过"；
2. `rt_ffc_bind()` 还要求：`dlsym("a7r_menu_product_v21")` 返回的指针指向本模块、`api[0]==1 && api[1]==36 && api[2]==0x3110d015`（abi/bytes/build，我们 `MP_BUILD=0x3110d015` ✓）、`api[4]` 是本模块内的函数（= 我们的 `query`）；
3. `rt_ffc_registry()` 用 `a7_menu_take_snapshot(...,0xffc,...)` 抓活动视图，要求 **bank 0 和 bank 1 各有一个 0xFFC 槽位**（`seen==3` 才返回真）；
4. `ffc_projection.c` 校验槽位：`index==24、id==0xffc、vptr==object+0x44、registry_matches==1`、`module=="/usr/lib/liba7r_menu_product_v21.so"`、`factory=="A7ProductViewFactory21"`；
5. 触摸按 `FFC_UP/DOWN/CENTER/BACK`（1..4）语义喂给我们的页面——即运行时会把触摸翻译成我们页面的按键动作。

### 未打通：`libproF9`（F910 侧车）读不到运行时
`pcmd F910`（op=2 query，128B 请求 / 26,476B 回复）能通（回 `A7TRR007`），但 `result=23` 且报告段为空 → 侧车找不到运行时的绑定（运行时是 owner 用 `dlopen(path,2)`=**RTLD_LOCAL** 加载的，侧车的 `RTLD_NOLOAD` 看不见）。
→ 想用 F910 做程序化验证，需要：把 owner 的 `load()` 改成 `dlopen(CORE_PATH, 2|0x100)`（RTLD_GLOBAL）后重新封印清单，或让侧车改用 `dl_iterate_phdr` 定位。

### 下一步（优先序）
1. **用户手指验证**：让用户轻触原厂菜单确认钩子生效（最快）；
2. 若 FFC 桥因"两 bank"不成立而拒绝我们的 View，则改在**我们模块内部**轮询触摸状态（`ViewSystem+0x14` 那路已被运行时占用，需要与运行时协商或走它暴露的 FFC 语义）；
3. 同时推进 v7 主菜单页（渲染不依赖输入）：把左轨 7 项 + 12 格做成该 View 的内容；
4. 验收四条：MENU 出 v7 / 触摸或按键可操作 / 冷启动保持 / 回滚可用。

### 当前装机
owner `b5f3db91…`（放宽 gate + 预算 16384）、触控 core `68f3fce6…`（放宽 pg_check 音频条件）、清单 `4e96c655…`、原厂 owner `.orig` 在位、菜单模块 `build/ui-owner2`。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-17 notes')
