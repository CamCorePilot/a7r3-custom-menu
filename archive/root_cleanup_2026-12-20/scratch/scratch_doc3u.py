# -*- coding: utf-8 -*-
p = r'dumps\deploy\HANDOFF_2026-12-08b.md'
d = open(p, encoding='utf-8').read()
anchor = '## 4. 本轮新增的工具/脚本'
assert d.count(anchor) == 1
add = """## 3u. 第二十一轮（2026-12-09 04:20）—— **自挂触摸钩子把相机搞进 PID_0994，需人工上电**

### 发生了什么
按 §3t 的计划实装了 `install_input_hook()`：读 `vm=*[view_manager_global]`、`vs=*(vm+0x14)`、把 `vs+0x14`（ViewSystem 输入回调单元）
写成我们的 `input_hook`（先保存原指针、卸载时写回）；钩子里只在"我们的页面已打开"时才解析触摸帧，其余情况直接链给原实现。
构建 94,100 B（sha256 `586ded5a…`），部署后冷启动 → **相机停在 PID_0994，且没有任何 bulk IN 端点**
（`open_camera` 报 "No in endpoint found"），WinUSB 绑定后也没有服务实例 → **无法软件恢复**。

### 最可能的原因（按可能性）
1. `vm+0x14` / `vs+0x14` 这条链在我们模块的上下文里取到的不是预期对象 → 写坏了一个随机 word（residency 时立刻执行，正好在 UI 起来之前 → 0994）；
2. 或者写对了，但钩子第一次被调用时 `hook_prev` 是错的 → 调用垃圾指针崩溃；
3. 不排除 `s.a.lean.event_id` 之类在钩子上下文不可用。

### 待用户动作
1. **拔电池/重新上电**；等 ~60 s 看是否回到 `PID_0BFF`：
   - 若回到 0BFF：很可能是 boot-guard 走了失败恢复路径，把原厂 `libIMDB.so` 换回来了（我们模块不再加载）→ 相机安全，之后要重新装扩展并**先做自愈**；
   - 若仍是 0994：再试一次冷启动（拔电池 5 s）；仍不行则说明 guard 未生效，需要更强恢复手段（Sony 官方 updater 的更新模式，或从 MSC 模式走 PMCA-RE 的 service 切换——两者都要求 UI/USB 可用）。
2. 恢复后**必须**先做自愈再继续实验（见下）。

### 必须补的自愈（下一轮第一件事）
把"坏模块会导致相机起不来"彻底消掉：在 `/etc/profile`（可写 vfat，开机必执行）里加一段：
`if [ -f /usr/lib/liba7r_menu_product_v21.so.good ]; then cmp -s ... || cp .good 覆盖; fi`
即开机前用已知好版本覆盖当前菜单模块；每次部署新模块成功后把新版本同时写成 `.good`。
这样即使推了新模块导致崩溃，下一次开机自动回到上一个好版本，不需要人工干预。

### 当前机上状态（可能已不可访问）
- 菜单模块 = `build/ui-touchhook`（94,100 B，有风险的版本）；
- owner `9f1fd6d9…`、触控 core `68f3fce6…`、清单 `baddc593…`、原厂 owner `.orig` 在位；
- **所有可用回滚件都在工作区**：`build/ui-v7b`（v7 页可渲染、无钩子）、`build/ui-start`（最早的安全版）、`build/owner-base`（原厂 owner）。

---

"""
d = d.replace(anchor, add + anchor)
open(p, 'w', encoding='utf-8').write(d)
print('handoff updated with the 0994 incident and recovery plan')
