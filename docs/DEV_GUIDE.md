# 二次开发与添加自定义菜单项指南

本指南基于主线源码树 [`src/v82/`](../src/v82/)，说明如何在本地**零风险离线开发、测试、QEMU 仿真**并安全部署你自己的 A7R III 自定义功能。

---

## 1. 源码结构速览

| 文件 / 目录 | 作用 |
|---|---|
| `src/v82/menu-ui/v7_menu_data.c` / `.h` | 菜单分类 `v7_cats`、分组 `v7_groups`、条目 `v7_items` 与选项文本表 |
| `src/v82/menu-ui/product.c` | 主控制器：生命周期、按键/触控路由、`v7_write_opt` 分发、硬件 LUT 守护、景深合成、定时 B 门、焦点记忆、场景预设 |
| `src/v82/menu-ui/graphics.c` | `WidgetServer` 渲染器（暗室三阶灰度、磨砂卡片、选项列表页、底栏提示） |
| `src/v82/menu-ui/option_pick.c` | 枚举选项弹层列表逻辑 |
| `src/v82/menu-ui/capture_gate.c` / `.h` | 景深合成与定时 B 门的互斥状态机（`CG_IDLE / CG_DOF / CG_ARMED / CG_EXPOSING / CG_RELEASING`） |
| `src/v82/menu-ui/lut_*_table.h` | 5×9×9 硬件 LUT 数组（405 个 `uint32_t`，每点 `Y/Cb/Cr` 有符号 7-bit） |
| `src/v82/tests/` | 离线 Python 与 C11 主机单测（无需任何固件文件即可运行） |
| `tools/emu/`、`build/vmR3/` | QEMU 仿真脚本与构建入口 |

---

## 2. 如何添加一个自定义菜单项（完整 4 步）

### 步骤 1：在 `src/v82/menu-ui/v7_menu_data.c` 注册条目与选项

1. 在 `v7_items[]` 对应分组末尾新增一条菜单项（同步更新 `v7_menu_data.h` 中的 `V7_ITEM_COUNT` 与分组项数 `v7_groups[...]`）：
   - 保持 `kind = 2`（枚举项）；
   - 对应选项文本加到 `v7_opts[]` 数组，并确保 `ofirst` / `ocount` 指向正确区间；
   - 如果需要自定义底栏说明，可在渲染逻辑（`graphics.c`）或触发时写 `tb_msg_text` + `tb_msg_ticks`。

> **提示**：如不想改变原有 `v7_items[]` 索引顺序（避免影响既有回归测试脚本），建议优先追加到对应扩展分组末尾（如 `B门定时` / `景深命名` 或 `驱动` / `手动辅助` 的末项）。

### 步骤 2：在 `src/v82/menu-ui/product.c` 编写索引查找与处理函数

参考现有扩展项（`tb_item`、`fmem_item`、`scene_item`、`lb_menu_set`）的标准模式，避免硬编码索引：

```c
/* 按中文名称查找条目索引，免疫菜单重排 */
static uint32_t my_item(void){
  static uint32_t it = 0xffffffffu;
  if(it >= 0xfffffffeu){
    it = 0xfffffffeu;
    for(unsigned i = 0; i < V7_ITEM_COUNT; i++){
      if(v7_items[i].kind != 2) continue;
      const char *z = v7_items[i].z, *t = "我的功能";
      while(*t && *z == *t){ z++; t++; }
      if(!*t && !*z){ it = i; break; }
    }
  }
  return it;
}

static unsigned my_menu_set(unsigned opt){
  /* 在这里执行你的逻辑；若为一次性动作可 return 0 让显示回到「关」 */
  tb_msg_text = "已执行我的功能";
  tb_msg_ticks = 30u;
  mp_trace_f("myfn", opt, 0, 0);
  return opt;
}
```

然后在 `v7_write_opt()`（`product.c` 约第 1575 行）挂载分支：

```c
  if(idx == my_item()) cand = my_menu_set(cand);
```

如果功能需要在**关闭菜单后继续运行**（例如后台定时器），把你的活跃条件并入 `DOF_ALIVE()` 宏，并在定时回调里驱动非阻塞状态机（严禁在 UI 线程里写长 `sleep` 阻塞界面）。

### 步骤 3：编写单测 + 编译校验

1. 运行无需固件的离线测试套件：
   ```bash
   python3 src/v82/tests/run_all_tests.py
   python3 tools/lut/test_cube_to_bin.py
   ```
2. 交叉编译 ARMv7 产物（需自备 FW 3.10 解包目录与 `zig 0.17.1`）：
   ```powershell
   powershell -ExecutionPolicy Bypass -File "build\vmR3\check.ps1"
   ```
   构建脚本会自动校验 `DT_RELCOUNT=0` 与无 `RWX` 段等动态库安全红线。

### 步骤 4：先在 QEMU 仿真验证，再上真机

- **严禁直接把未经过离线测试/仿真验证的 `.so` 刷入真机。**
- 在 WSL QEMU 中跑菜单 UI / 按键 / 状态机回归（参考 `build/vmR3/run_ext_verify.py`）；
- 部署真机前确认机身仍有完好的 `.good` 回滚备份，并使用原子替换脚本：
  ```powershell
  .\.venv\Scripts\python.exe tools\deploy_so.py build\vmR3\check\liba7r_menu_product_v21.so --direct
  ```

---

## 3. 真机开发踩坑红线（血泪经验）

1. **OSAL 邮箱消息头必清零**：向 `InfraInput` 队列 `0x007a0020` 投递消息时必须设置 `m[-1] = 0u`，否则原厂可能丢弃释放事件导致按键卡死。
2. **AF-C + BLE 遥控快门防粘滞**：连续自动拍摄（如 HDR 第 2、3 张 / 星轨）务必先切 `MF`（`pm_set(17, 6)`），全部结束后再延迟恢复原对焦模式；否则在 AF-C 下可能触发原厂对焦锁存。
3. **硬件 LUT 门控与横纹**：纯色度表（`ΔY = 0`）可用 `20ms` 守护保底使静态 JPEG 100% 变色；带亮度偏移表（如 `星空暗红`）必须降为 `3000ms` 稀少兜底，否则成片会出现水平白纹。
4. **USB3 / WinUSB 稳定性**：不要在 Windows 后端初始化时对 A7R3 端点主动发 `WinUsb_ResetPipe` / `AUTO_CLEAR_STALL`，易触发 `Win32 error 433` 掉线；每次会话结束务必 `leave_service_mode=True` 退回 `PID_0BFF`。
5. **Ext2 `/usr` 写入安全**：始终遵循 `/tmp_bt` → `cp *.new` → `sha1sum` → `sync` → `mv` → `sync` → `mount -o remount,ro /usr`，切勿原地 `cat >` 覆盖运行中的 `.so`。
6. **标签长度限制**：原厂 `WidgetServer` 单个 `GEN_Label` 文本 ≤ 63 字节，超长会截断甚至破坏 UTF-8 多字节字符。
