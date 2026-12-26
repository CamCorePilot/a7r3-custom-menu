# A7R III FW 3.10｜B 门 14 位 RAW 社区方案复核

2026-12-20。补充 [RAW14_FEASIBILITY.md](RAW14_FEASIBILITY.md)。离线比对，未连接相机、未安装或运行外部模块、未更改 v8.1。结论更新为「已有开源实现，目标固件字节匹配，运行兼容性和成片位深待验证」。

## 先确认要解决的场景

根据[索尼官方限制表](https://www.sony.com/zh-cn/electronics/support/articles/00229990)，ILCE-7RM3 关闭静音拍摄时，普通单拍压缩和未压缩 RAW 均可 14 位。BULB 或实际触发长曝光降噪时，两种 RAW 都为 12 位。普通定时 30 秒与 B 门曝光 30 秒应分开。不能把限制解释为到达某个时长便一律降位。社区[操作说明](https://github.com/Kevin2651486613/a7r3-ram-extension-menu/blob/main/docs/OPERATION_MANUAL.md)明确保留长曝降噪时的 12 位回退；其「扩展长曝档位」是另一个功能。

## 公开来源与对照

- [Kevin2651486613/a7r3-ram-extension-menu v3.2](https://github.com/Kevin2651486613/a7r3-ram-extension-menu/releases/tag/v3.2)，标签提交 ed0df39fb3fa7ff0bbf86414e7f2141d7efeb833。v3.2 发布资产 a7r3_fl4.ko 为 39,084 字节，SHA256 db94ba00afc3d8ba41af422e2ccfc12d14cc8d6a1ce0b9a3024fb4f59f26a6a7。对标签下 prebuilt 同名文件在内存中计算得到相同值。它同时含原版与修改版的两个完整比对窗口，各一次。未执行其中的代码。
- [用户态菜单](https://github.com/Kevin2651486613/a7r3-ram-extension-menu/blob/v3.2/src/modules/a7r3_bulb14.c)查询状态并请求开关，成功才更新缓存。[综合内核模块](https://github.com/Kevin2651486613/a7r3-ram-extension-menu/blob/v3.2/src/kmod/a7r3_fl4.c)负责实际切换，同时还包含 LUT、画幅等其他功能，并非单一 RAW 模块。它与现有成像管线和菜单的共存性未知。
- [独立模块源文件](https://github.com/Kevin2651486613/a7r3-ram-extension-menu/blob/v3.2/src/kmod/a7r3_bulb14.c)和[共享逻辑](https://github.com/Kevin2651486613/a7r3-ram-extension-menu/blob/v3.2/src/kmod/a7r3_bulb14_data.h)更适合作为研究对象。[构建脚本](https://github.com/Kevin2651486613/a7r3-ram-extension-menu/blob/v3.2/tools/build_lut_kmod.py)列出 a7r3_bulb14.ko，v3.2 发布附件里未见该独立二进制。独立版按装载/卸载控制，综合版提供运行时菜单接口，不可直接互换。复用源码前核对[许可证](https://github.com/Kevin2651486613/a7r3-ram-extension-menu/blob/main/LICENSE)。
- 标签 v3.2 与检索时 main 提交 2d85a969e4d80c29781187048cee7b89c67b9c18 的上述两个 bulb14 C 文件和共享头文件逐字节相同。

## 技术判断

1. 改动位于 av-cam.bin 的运行期代码。对照 Thumb 反汇编，修改了进入模式转换分支的条件和检查字段，保留原有模式映射与后续处理。共享窗口 96 字节，6 个半字中有 9 个字节不同。没有在该实现中看到 ARW 像素重编码或仅重写 EXIF。成像管线内部字段的确切含义、传感器读出精度仍需独立证据。
2. 两个版本均比较运行期代码与预期签名，遇未知状态会拒绝切换；有同步、缓存维护、读回验证和异常恢复逻辑。独立版记录本次是否改动，仅在自身修改时尝试卸载恢复。以上并不保证异常掉电、休眠、RTOS 同步或其他模块并存安全。
3. 现有项目 src/a7r3-native-ui/menu-ui/v7_menu_data.c 第 37 项只是菜单占位。当前 v8.1-fix1 没有此功能。建议先做独立验证，不引入整套综合模块；未来菜单名建议「B 门 14 位 RAW」，无后端或未确认支持时显示不可用。
4. 还需确认目标内核导出符号、模块 ABI、实时内存状态、现有 LUT 及快门音组件的共存。源码与磁盘文件吻合不代表实时地址必然可用。

## 本地可复核证据

- unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha3_unpacked/av-cam.bin、build/av-cam.bin、WSL ~/emu/inputs-fxdmf14/av-cam.bin 的 SHA256 均为 35e3ff3f931fa725928ab8c7493d4b9842e1f90c3fa7b90ab4e23274256dd800。
- 从上游头文件解析原始 96 字节后，在本地原厂文件中全文件查找恰有一处，位置与源码声明一致。该窗口 SHA256 为 d70027f0f1f15be0bb46f3274d60df0606419270df3ae00da5ccad20b2150f7a。未写入任何镜像。
- 原厂离线 accel.ko 与公开综合模块的 vermagic 字符串均为 3.0.27_nl-rt106+ SMP preempt mod_unload ARMv7。仅通过初步版本检查。
- 未找到可独立复核的同条件公开 B 门原始 ARW 前后样本。本地此前分析的 33 张均为 1/30 秒，不适合验证 B 门。

## 检测方法需先修正

tools/raw14_analyzer.py 的 classify() 仅按低两位非零比例判 14 位。用 0 至 4095 的整数各乘 4 后加固定偏置 1、2、3，三种样本均只有 4096 种码值，函数却全部返回 14-bit。旧报告中 14 位标签、未压缩状态仍有参考意义，有效精度结论应撤回。后续应按 CFA 通道分组检查余数分布、缺码、相邻有效码间距、黑电平与饱和剪裁，同时保留未知选项。码值分布也不能单独证明 ADC 有效位数。

后续如另行获准实测，用固定光源、手动曝光、固定 ISO 与光圈、单拍、静音关、未压缩 RAW、关闭长曝降噪，分别比较普通定时、原厂 BULB、启用后 BULB 三组相同时长照片，另加长曝降噪开启并确实生效的对照组。每组重复，记录实际曝光和原始像素分布。暂不在正式固件上启用。
