# Sony A7R III (ILCE-7RM3) QEMU 11.1.3 硬件仿真补丁与模型

本目录保存了用于离线验证自定义菜单、双向镜头对焦、触控、前拨轮、定时 B 门 HDR / 星轨与硬件 LUT 预览的 QEMU 源码改动（基于 `QEMU 11.1.3` + [`AlphaPrism-dev/prism-research`](https://github.com/AlphaPrism-dev/prism-research) 演进）。

> **合规声明**：所有 `.c` / `.h` 文件均为纯 C 硬件模拟源码（`SPDX-License-Identifier: GPL-2.0-or-later`），**不包含任何 Sony 官方固件二进制、镜像或编译产物（`qemu-vmmotor` 需用户自行构建）**。

## 目录内容

- `qemu-modified.patch`：对 QEMU 11.1.3 上游 11 个核心文件的最小修改（`+184 / -24` 行）。
- `new-files/`：35 个 CXD90014 / CXD90045 平台与相机外设硬件模型（`.c` / `.h`），包含：
  - `hw/arm/sony_a6400.c`：整机板级连线与机器配方（含 `ilce_7m3`）
  - `hw/misc/cxd90045_lens.c`：双向对焦马达与对焦距离编码器模型（`VM_ENCODER` / `VM_DIST` / 限位撞墙）
  - `hw/misc/cxd90045_tpu.c` / `cxd90014_vph.c`：物理快门、前拨轮与触控屏（`TOUCHSCREEN=1` + QMP 触摸坐标）
  - `hw/misc/cxd90045_cam.c` / `cxd90045_camcore.c`：CamCore LUT 寄存器与取景预览模型
  - `hw/misc/cxd90045_imola.c`、`cxd90045_jpeg.c`、`cxd90045_audio.c`、`hw/usb/cxd90045_dwc3.c` 等

## 套用与编译方式（Linux / WSL2）

```bash
# 1. 准备 QEMU 11.1.3 源码树
git clone --depth 1 --branch v11.1.3 https://gitlab.com/qemu-project/qemu.git sony-a6400-qemu-11.1.3
cd sony-a6400-qemu-11.1.3

# 2. 套用修改补丁并拷入硬件模型源码
git apply /path/to/repo/tools/emu/qemu-patches/qemu-modified.patch
cp -r /path/to/repo/tools/emu/qemu-patches/new-files/* .

# 3. 编译 arm-softmmu（按 prism-research 指南配置依赖）
mkdir -p build && cd build
../configure --target-list=arm-softmmu --disable-werror
make -j$(nproc)
cp qemu-system-arm qemu-vmmotor
```

## 配套自动化回归脚本

见 [`tools/emu/vmR3/`](../vmR3/)：
- `run_ext_verify.py`：7 档 LUT + 场景预设 + 焦点记忆 A/B + HDR 3 张全链路验证
- `run_prod_bulb.py`：定时 B 门取消 / 释放 / 落卡回归
- `run_touch_fdial.py`：触控屏与前拨轮切页回归
- `run_p0_verify.py` / `run_p1_verify.py` / `run_p2_verify.py`：分层 UI 与功能验收
- `wheel.py`：TPU 拨轮注入工具（切 M 档 / `BULB`）
