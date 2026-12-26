# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3l. 第十二轮（2026-12-09 01:48）—— 触控运行时：已编译、已装机，但 owner 的可选加载器没放行

### 关键发现：工作区里本来就有同机身的触控接管工程
`src/a7r3-full-touch`（V17，目标就是 **ILCE-7RM3 FW 3.10**）：
- 触控输入桥：`ViewSystem + 0x14` 单点回调桥，原样透传原厂后再按"当前顶层活动视图"分流（`input_hook.cpp`）；
- 覆盖：原厂主菜单 0xAA、Fn 0x44、IroiroCon 0x60、**原生自定义菜单 View 0xFFC（我们的 v7 页）**、回放 ViewZoomPb 0xD3 双指缩放；
- 触控源：`InfraInput 0x11013008 / 0x11013001` 原始触控帧（多点坐标 + 接触掩码）；
- 加载方式：由**已装的 owner**（`liba7r_startup_full_v14.so`）通过 128B 外部清单 `A7TBM001` 在 `phase==22 && LP_ACTIVE` 时按需 `dlopen` /usr/lib/liba7r_touch_full_runtime_v7.so。

### 本轮做了什么
1. 读出真机 owner 的 SHA-256 = `fc1f5b19d0a9b57f6643417ca36ba5927bd40465b353d476ecc88731060a9a19`（与移交文档一致）；
2. `touch-core/build_core.py --fw-root <nflasha7_unpacked> --out-dir build/touch --owner-sha256 fc1f5b19…` 编译成功：
   - `liba7r_touch_full_runtime_v7.so` 163,636 B（导出 `A7R_Touch_Autostart`，入口偏移 145,648）
   - `a7r_touch_boot_v1.bin` 128 B（sealed：owner_sha256=fc1f5b19…，nonce c9172e5d…）
   - `libproF9.so` 7,188 B（0xF910 诊断侧车）
3. 装机（`/usr/lib`，core 0555 / manifest 0444 / sidecar 0555，`sync`，冷启动两次复核）：
   - `/proc/<im>/maps` 里 **`a7r_touch` 出现 0 次** → **owner 没加载触控运行时**；
   - owner 自身的 `a7r_startup` 7 段、我们的 `menu_product` 7 段都在 → owner 正常。

### 为什么没加载（已定位到门控）
owner 的 `touch_owner_gate()`（`startup-owner/autoload/touch_owner_gate.c`）要求**全部满足**：
```
phase==22 && ready==1 && !stop && !error && !final_requested &&
ingress_error==0 && prepared==1 && owner_error==0 && bootstrap_error==0 &&
bootstrap_ready==1 && ui_tid>=2 &&
(request==1 && bootstrap_state==3)  或  (request&7==LO_ACT && gen && act_claim==gen && bootstrap_state∈{3,4})
并且 s->audio.phase==LP_ACTIVE && s->menu.control.phase==LP_ACTIVE 且两个 word 的低位为 0
```
任一不满足就**静默跳过**（设计上"可选失败只记诊断"）。另外 `verify()` 里还有一处可疑比较
（`vf_identity_equal(c->verifier.snapshot+1,&c->owner_identity)`，而 `owner_identity` 是在 `manifest_read()` 里用**清单文件**的 stat 赋的）
—— 若这段确实是当前装机 owner 的逻辑，则清单校验永远不可能通过，这解释了"文件都在、就是不加载"。

### 下一步（按性价比）
1. **读 owner 的 loader 判决**：owner 有 2048 word 的 `publish_cache`，先确认它有没有对外通道（`libproF7/BC`？还是只有 boot-guard 日志）；拿到 `tl_report` 的 stage 就知道是"门控未开"还是"校验失败"；
2. 若确认是 `owner_identity` 那处比较：用工作区源码重建 owner（`src/a7r3-boot-runtime`）并**先离线跑它的 3,400 条 optional_loader 断言**，再考虑替换装机 owner（风险高：owner 是回滚链的核心，必须保留 `libIMDB.a7r-factory.so` 回滚源）；
3. 触控一旦加载成功，View 0xFFC（我们的 v7 页）就由 `ffc_runtime_bridge.c` 接管触控 —— 即"我们的第三方菜单 + 触摸操作"。

### 当前装机（本轮结束时）
- `/usr/lib/liba7r_touch_full_runtime_v7.so`（163,636 B）、`/usr/lib/a7r_touch_boot_v1.bin`（128 B）、`/usr/lib/libproF9.so` 已安装但**未被加载**（惰性：owner 校验失败后 `verify_failed=1` 不会每 tick 重试）；
- 相机普通 USB（`PID_0BFF`）、`/usr` ro、原厂菜单正常、我们的 v7 模块仍常驻并接管 MENU。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with round-12 notes')
