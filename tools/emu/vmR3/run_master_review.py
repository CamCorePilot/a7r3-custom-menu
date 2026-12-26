"""老法师视角离线 QEMU 全界面巡检 + 高频盲操 + 极限混拍压测脚本。
纯离线使用 qemu-vmmotor 与最新无探针正式包 build/vmR3/check/liba7r_menu_product_v21.so。
支持：
  --phase ui     : tbvm102 默认快捷页/选项页/触控切tab巡检 + 高频盲操/拨轮压测
  --phase stress : tbvm103 全核心EXT项选项页截图 + 景深命名中途反悔中止 + B门/景深/14bit极限交替连招
"""
import argparse, hashlib, os, re, shutil, signal, struct, subprocess as sp, sys, time
from pathlib import Path

sys.path.insert(0, "tools/emu")
import emu_ui as u


def read_from(ser: Path, start_pos: int = 0) -> str:
    if not ser.exists():
        return ""
    return ser.read_bytes()[start_pos:].decode("utf-8", errors="replace")


def serial_len(ser: Path) -> int:
    return ser.stat().st_size if ser.exists() else 0


def wait_serial(ser: Path, pattern: str, limit: int = 360, start_pos: int = 0) -> str:
    t0 = time.time()
    while time.time() - t0 < limit:
        if ser.exists():
            txt = read_from(ser, start_pos)
            if re.search(pattern, txt):
                return txt
        time.sleep(0.5)
    raise RuntimeError(f"timeout waiting for {pattern}")


def wheel(tag: str, ch: int, step: int, count: int, delay: int = 270):
    sp.run([sys.executable, "build/vmR3/wheel.py", tag, f"{ch},{step},{count},{delay}"], check=True)


def make_quick_bin(dst: Path, idxs):
    """按 src/v82/menu-ui/quick_edit.c 生成合法 QK01 /tmp/a7r_quick.bin。"""
    txt = Path("src/v82/menu-ui/v7_menu_data.c").read_text(encoding="utf-8")
    im = re.search(r"v7_item_id\[.*?\]\s*=\s*\{(.*?)\};", txt, re.S)
    ids = [int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]+", im.group(1))]
    body = b"QK01" + b"".join(struct.pack("<I", ids[i]) for i in idxs)
    h = 0x811C9DC5
    for b in body:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    dst.write_bytes(body + struct.pack("<I", h))


def touch_tap(tag: str, x640: int, y480: int, hold: float = 0.25):
    """尝试通过 QEMU HMP 向 touchscreen 发送点击（绝对/相对坐标试探）。"""
    # QEMU HMP mouse_move 为相对位移；若存在绝对坐标设备可用 input-send-event，先用 HMP 探一下
    # 实测 HMP 支持 mouse_move dx dy / mouse_button 1 / 0
    u.hmp(tag, [f"mouse_move -1000 -1000", "sleep 0.1", f"mouse_move {x640} {y480}", "sleep 0.1", "mouse_button 1", f"sleep {hold}", "mouse_button 0"])


def setup_vm(tag: str, so_path: str, quick_idxs=None, touchscreen: bool = False):
    h = Path.home()
    e = h / "emu"
    r = e / ("run-" + tag)
    shutil.rmtree(r, ignore_errors=True)
    shutil.rmtree(e / ("inputs-" + tag), ignore_errors=True)
    r.mkdir()
    (r / "work").mkdir()

    so_dst = e / "probe_module" / (tag + ".so")
    shutil.copyfile(so_path, so_dst)
    sha = hashlib.sha256(so_dst.read_bytes()).hexdigest()
    print(f"[{tag}] so={so_path} sha256={sha}", flush=True)
    sp.run(["bash", "tools/emu/make_v7_inputs.sh", "inputs-" + tag],
           env=dict(os.environ, MENU=str(so_dst)), check=True)
    pr = r / "profile"
    pr.write_text(Path("tools/emu/guest_profile.sh").read_text().replace("tail -n 14", "tail -n 300"))
    sp.run(["mcopy", "-o", "-i", str(e / ("inputs-" + tag) / "emmc.img") + "@@188743680",
            str(pr), "::profile"], check=True)
    if quick_idxs is not None:
        qbin = r / "a7r_quick.bin"
        make_quick_bin(qbin, quick_idxs)
        sp.run(["mcopy", "-o", "-i", str(e / ("inputs-" + tag) / "emmc.img") + "@@188743680",
                str(qbin), "::a7r_quick.bin"], check=True)

    q = h / "prism-research/emulators/qemu-a6400"
    script = q / ("vm-" + tag + ".sh")
    script.write_text((q / "run-a7r3.sh").read_text().replace("$Q/build/qemu-system-arm", "$Q/build/qemu-vmmotor"))
    card = r / "card.img"
    sp.run(["cp", "--sparse=always", e / "run-fx241/card.img", card], check=True)

    env = dict(
        os.environ,
        A6400_PACKAGED_DATA_DIR=str(e / ("inputs-" + tag)),
        RECIPE="ilce_7m3",
        RUN_DIR=str(r / "work"),
        SERIAL="file:" + str(r / "serial.log"),
        TIMEOUT="1500",
        EMOUNT_LENS="fe50f18",
        PCIE_CARD_READER="0",
        TOUCHSCREEN="1" if touchscreen else "0",
        QEMU_EXTRA=(
            f"-drive if=none,id=a6400-sd,file={card},format=raw "
            f"-qtest unix:{r}/qt.sock,server=on,wait=off -qtest-log /dev/null "
            f"-icount shift=1,sleep=on -monitor unix:{r}/hmp.sock,server,nowait "
            f"-d unimp -D {r}/unimp.log"
        ),
    )
    for k in list(env):
        if k.startswith(("RM3_", "VM_")) or k == "QODER_2623_CLEAR":
            env.pop(k)
    env.update(
        RM3_FOCUSLOG="1", RM3_LENSLOG="1", RM3_HS="1", RM3_WIRE="1",
        SUBMICRO_LENS_POWER="1",
        VM_ENCODER="1", VM_SCALE="4", VM_LIMIT="1",
        VM_SYNC_SEQ="3", VM_DIST="1", VM_DIST_BASE="288",
        VM_DIST_DIV="1", VM_DIST_F07="9",
    )
    return r, q, script, card, env


def stop_vm(boot, r: Path, logf):
    try:
        os.killpg(boot.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    sp.run(["pkill", "-9", "-x", "qemu-vmmotor"], check=False)
    try:
        boot.wait(timeout=5)
    except Exception:
        pass
    time.sleep(1)
    for sock in ("hmp.sock", "qt.sock"):
        (r / sock).unlink(missing_ok=True)
    logf.close()


def run_ui_phase(tag: str, so_path: str):
    """tbvm102: 原装默认快捷页 + 选项页 + 触控试探 + 高频盲操与转盘压测。"""
    r, q, script, card, env = setup_vm(tag, so_path, quick_idxs=None, touchscreen=True)
    logf = (r / "run.out").open("wb")
    boot = sp.Popen(["bash", str(script)], cwd=q, env=env, start_new_session=True, stdout=logf, stderr=sp.STDOUT)
    t0 = time.time()
    ser = r / "serial.log"
    try:
        wait_serial(ser, r"\[\s*(?:2[1-9]|[3-9]\d)\.", 300)
        print(f"[{time.time()-t0:.1f}s] booted", flush=True)
        # 避开首次 ~28.5s 开机期自动关菜单：先截一张取景主页，等至 guest >= 30s 后再进菜单
        u.shot(tag, str(r / "00_liveview.png"))
        wait_serial(ser, r"\[\s*(?:3[1-9]|[4-9]\d)\.", 180)
        print(f"[{time.time()-t0:.1f}s] past 31s guest, opening menu", flush=True)

        # 1) 打开默认快捷页（真实用户第一眼）
        u.keys(tag, ("m",), 2.5)
        u.shot(tag, str(r / "01_quick_default.png"))
        print(f"[{time.time()-t0:.1f}s] shot 01_quick_default", flush=True)

        # 2) 默认快捷页中 q7=硬件LUT色彩(39), q8=景深合成(21), q0=文件格式(17), q3=对焦模式(2)
        # 从 q0 -> up 到 q6, right 到 q7(硬件LUT色彩) -> ret 打开选项页
        u.keys(tag, ("up", "right", "ret"), 1.8)
        u.shot(tag, str(r / "02_pick_lut.png"))
        # 选第2项（暖调）看生效与快捷页状态，再按 m 退回快捷页（此时选中暖调）
        u.keys(tag, ("down", "ret"), 1.8)
        u.shot(tag, str(r / "03_quick_lut_warm.png"))

        # 移到 q8(景深合成) -> ret 打开选项页 -> 截屏 -> m 取消返回
        u.keys(tag, ("right", "ret"), 1.8)
        u.shot(tag, str(r / "04_pick_dof.png"))
        u.keys(tag, ("m",), 1.8)

        # 移到 q0(文件格式) 打开选项页看原厂项枚举渲染
        u.keys(tag, ("down", "right", "ret"), 1.8)
        u.shot(tag, str(r / "05_pick_filefmt.png"))
        u.keys(tag, ("m",), 1.8)

        # 3) 尝试用触控点顶部 tab 1(拍摄, x=10+90*1+45=145, y=26) 看 QEMU touchscreen 是否通
        pos_tp = serial_len(ser)
        touch_tap(tag, 145, 26, 0.3)
        time.sleep(2.0)
        u.shot(tag, str(r / "06_after_touch_tab1.png"))
        tp_log = read_from(ser, pos_tp)
        print(f"[{time.time()-t0:.1f}s] touch test rail/tap matches: {len(re.findall(r' (?:rail|tap) ', tp_log))}", flush=True)

        # 4) 高频盲操压测：超短间隔 0.25s 连按 28 次方向键 + 选项页连进连出
        pos_spam = serial_len(ser)
        spam_keys = [
            "right", "right", "down", "down", "left", "left", "up", "up",
            "right", "down", "left", "up", "right", "right", "down", "left",
            "ret", "down", "down", "m",
            "right", "ret", "down", "m",
            "up", "left", "down", "right",
        ]
        t_spam = time.time()
        u.keys(tag, spam_keys, 0.25)
        time.sleep(2.5)
        u.shot(tag, str(r / "07_after_key_spam.png"))
        spam_log = read_from(ser, pos_spam)
        print(f"[{time.time()-t0:.1f}s] key spam ({len(spam_keys)} keys, wall={time.time()-t_spam:.1f}s) "
              f"key_ev={len(re.findall(r' key ', spam_log))} draw_ev={len(re.findall(r' draw ', spam_log))}", flush=True)

        # 5) 菜单内高速转盘压测（control wheel ch=0 顺时针 16 格，60ms/格）
        pos_wh = serial_len(ser)
        wheel(tag, 0, 4, 16, 60)
        time.sleep(2.5)
        u.shot(tag, str(r / "08_after_wheel_spam.png"))
        wh_log = read_from(ser, pos_wh)
        print(f"[{time.time()-t0:.1f}s] wheel spam ch=0x16 key_ev={len(re.findall(r' key ', wh_log))} "
              f"sel_ev={len(re.findall(r' sel ', wh_log))}", flush=True)

        # 6) 连续 4 轮快速按 MENU 开关菜单压测（检查图层泄漏 / gdmis / uncertain）
        pos_tog = serial_len(ser)
        for i in range(4):
            u.keys(tag, ("m",), 1.8)   # 关
            u.keys(tag, ("m",), 2.2)   # 开
        time.sleep(2.0)
        u.shot(tag, str(r / "09_after_menu_toggle4.png"))
        tog_log = read_from(ser, pos_tog)
        print(f"[{time.time()-t0:.1f}s] 4x menu toggle copen={len(re.findall(r' copen ', tog_log))} "
              f"cclose={len(re.findall(r' cclose ', tog_log))} s1x={len(re.findall(r' s1x ', tog_log))}", flush=True)

        # 7) 切回原厂菜单测试？不，先退出菜单拍一张常规单拍确认菜单高频折腾后相机本体拍照完全正常
        u.keys(tag, ("m",), 2.0)
        u.keys(tag, ("spc:150",), 3.0)
        time.sleep(25)
        u.shot(tag, str(r / "10_after_normal_shot.png"))
        print(f"[{time.time()-t0:.1f}s] post-stress normal shot done", flush=True)
    finally:
        stop_vm(boot, r, logf)
    sp.run(["mcopy", "-o", "-i", str(card) + "@@1048576", "::/DCIM/100MSDCF/*", str(r)], check=False)
    print(f"[{tag}] UI PHASE DONE elapsed={time.time()-t0:.1f}s", flush=True)


def run_stress_phase(tag: str, so_path: str):
    """tbvm103: 全核心EXT项巡检截图 + 景深命名中途反悔中止 + 定时B门/14位RAW/景深极限混拍压测。"""
    # q0=188优先卡槽, q1=209定时B门, q2=210自定义秒数, q3=212景深命名,
    # q4=39长曝14位RAW, q5=156 Wi-Fi 5GHz提速, q6=50自定义快门音, q7=40硬件LUT色彩, q8=21景深合成
    idxs = [188, 209, 210, 212, 39, 156, 50, 40, 21]
    r, q, script, card, env = setup_vm(tag, so_path, quick_idxs=idxs, touchscreen=False)
    logf = (r / "run.out").open("wb")
    boot = sp.Popen(["bash", str(script)], cwd=q, env=env, start_new_session=True, stdout=logf, stderr=sp.STDOUT)
    t0 = time.time()
    ser = r / "serial.log"
    try:
        wait_serial(ser, r"\[\s*(?:3[1-9]|[4-9]\d)\.", 360)
        print(f"[{time.time()-t0:.1f}s] booted past 31s", flush=True)

        # 1) 打开全 EXT 定制快捷页，切优先卡槽 -> 插槽2，顺便截满屏 EXT 快捷页
        pos0 = serial_len(ser)
        u.keys(tag, ("m",), 2.2)
        u.shot(tag, str(r / "s00_quick_all_ext.png"))
        # q0 优先卡槽切插槽2
        u.keys(tag, ("ret",), 2.0)
        wait_serial(ser, r" pmw 000000bb ", 60, pos0)

        # 2) 巡检每个 EXT 项页面与提示行：
        # q1=定时B门：打开选项页截屏 -> 取消
        u.keys(tag, ("right", "ret"), 1.8)
        u.shot(tag, str(r / "s01_pick_tb.png"))
        u.keys(tag, ("m",), 1.8)

        # q2=自定义秒数(600项)：打开选项页 -> 截第1页 -> 连按5次右键翻页 -> 截翻页后 -> 取消
        u.keys(tag, ("right", "ret"), 1.8)
        u.shot(tag, str(r / "s02_pick_tbsec_p1.png"))
        u.keys(tag, ("right", "right", "right", "right", "right"), 0.8)
        time.sleep(1.0)
        u.shot(tag, str(r / "s03_pick_tbsec_p6.png"))
        u.keys(tag, ("m",), 1.8)

        # q5=Wi-Fi 5GHz提速(q2->down到q5)：切换至 CH149(ret 两次：自动->CH36->CH149) 截底部提示行
        u.keys(tag, ("down", "ret"), 1.8)
        u.shot(tag, str(r / "s04_wifi5g_ch36.png"))
        u.keys(tag, ("ret",), 1.8)
        u.shot(tag, str(r / "s05_wifi5g_ch149.png"))
        # 复原回自动
        u.keys(tag, ("ret",), 1.5)

        # q4=长曝14位RAW(q5->left到q4)：开启(ret)
        u.keys(tag, ("left", "ret"), 2.0)
        u.shot(tag, str(r / "s06_bulb14_on.png"))

        # q3=景深命名(q4->left到q3)：开启 DOF(ret 一次：关->DOF)
        u.keys(tag, ("left", "ret"), 2.0)
        u.shot(tag, str(r / "s07_dofname_dof.png"))

        # q6=自定义快门音(q3->down到q6)：打开选项页截屏 -> 选第2项截提示行
        u.keys(tag, ("down", "ret"), 1.8)
        u.shot(tag, str(r / "s08_pick_shutter_snd.png"))
        u.keys(tag, ("down", "ret"), 2.0)
        u.shot(tag, str(r / "s09_shutter_snd_hint.png"))

        # q7=硬件LUT色彩(q6->right到q7)：选自定义(第4项，无导入槽) 截提示行
        u.keys(tag, ("right", "ret"), 1.8)
        u.keys(tag, ("down", "down", "down", "ret"), 2.0)
        u.shot(tag, str(r / "s10_lut_custom_empty.png"))

        # === 场景 A：景深命名(DOF) + 景深合成(各2张) 中途反悔按 MENU 强杀中止 ===
        # 当前在 q7 -> right 到 q8(景深合成) -> ret -> down(各2张) -> ret
        pos_a = serial_len(ser)
        u.keys(tag, ("right", "ret", "down", "ret"), 2.2)
        wait_serial(ser, r" dsidle ", 120, pos_a)
        print(f"[{time.time()-t0:.1f}s] Scene A: DOF armed with DOF_NAME=DOF", flush=True)
        time.sleep(2.0)
        # 按快门启动景深合成
        u.keys(tag, ("spc:150",), 2.0)
        # 等待至少出现 1 次 dscall（第一张拍完、开始走马达）后立刻按 MENU 强行反悔中止！
        wait_serial(ser, r" dscall ", 120, pos_a)
        print(f"[{time.time()-t0:.1f}s] Scene A: dscall seen -> pressing MENU to abort mid-stack!", flush=True)
        u.keys(tag, ("m",), 2.5)
        wait_serial(ser, r" dsend ", 180, pos_a)
        print(f"[{time.time()-t0:.1f}s] Scene A: dsend seen after abort; waiting for dnclr & flush", flush=True)
        # 等待延迟落卡 + dnclr 自动恢复前缀（最多 90s）
        try:
            wait_serial(ser, r" dnclr ", 120, pos_a)
            print(f"[{time.time()-t0:.1f}s] Scene A: dnclr CONFIRMED after mid-stack abort!", flush=True)
        except RuntimeError:
            print(f"[{time.time()-t0:.1f}s] Scene A: WARNING dnclr NOT seen within 120s!", flush=True)
        time.sleep(15)
        # 如果按 MENU 强杀时顺带打开了菜单，先检查并确保处于取景态；为了稳妥观察一下 serial 里 copen/cclose
        tail_a = read_from(ser, pos_a)
        copen_a = len(re.findall(r" copen ", tail_a))
        cclose_a = len(re.findall(r" cclose ", tail_a))
        print(f"[{time.time()-t0:.1f}s] Scene A menu balance: copen={copen_a} cclose={cclose_a}", flush=True)
        if copen_a > cclose_a:
            u.keys(tag, ("m",), 2.5)
        # 补拍 1 张普通单拍，验证前缀已干净恢复回 DSC 而非粘连成 DOF！
        u.keys(tag, ("spc:150",), 3.0)
        print(f"[{time.time()-t0:.1f}s] Scene A: post-abort normal shot fired; waiting 35s", flush=True)
        time.sleep(35)

        # === 场景 B：极限交替混拍 ===
        # B1: 后拨轮 ch=1 把 M 档快门拨到 BULB
        wheel(tag, 1, -4, 17, 270)
        time.sleep(5)
        u.shot(tag, str(r / "s11_bulb_ready.png"))

        # B2: 开菜单（v7_selected 仍在 q8）-> up(q5)->up(q2)->left(q1 定时B门) -> ret -> up(自定义1秒, 选项9) -> ret -> m 退出
        pos_b1 = serial_len(ser)
        u.keys(tag, ("m", "up", "up", "left", "ret", "up", "ret"), 2.0)
        wait_serial(ser, r" tbm 00000001 ", 120, pos_b1)
        u.keys(tag, ("m",), 2.5)
        time.sleep(3)
        u.keys(tag, ("spc:150",), 2.5)
        wait_serial(ser, r" tbrr ", 180, pos_b1)
        print(f"[{time.time()-t0:.1f}s] Scene B1: 1s timed BULB auto-released (with bulb14 ON); waiting 45s", flush=True)
        time.sleep(45)

        # B3: 紧接着再布防 45秒定时B门并 6s 二次取消
        pos_b2 = serial_len(ser)
        # 重开菜单 v7_selected 仍在 q1(定时B门) -> ret -> down(45秒) -> ret -> m 退出
        u.keys(tag, ("m", "ret", "down", "ret"), 2.0)
        wait_serial(ser, r" tbm 00000001 00000002 ", 120, pos_b2)
        u.keys(tag, ("m",), 2.5)
        time.sleep(3)
        u.keys(tag, ("spc:150",), 2.5)
        wait_serial(ser, r" tbpr 00000000 00000003 ", 90, pos_b2)
        time.sleep(6)
        u.keys(tag, ("spc:150",), 2.5)
        wait_serial(ser, r" tbrr ", 180, pos_b2)
        print(f"[{time.time()-t0:.1f}s] Scene B2: 45s timed BULB cancelled at 6s; waiting 45s", flush=True)
        time.sleep(45)

        # B4: 拨回正常快门（离开 BULB，ch=1 顺时针 17 格）并立刻再来一轮完整 5 张 DOF 包围！
        wheel(tag, 1, 4, 17, 270)
        time.sleep(5)
        pos_b3 = serial_len(ser)
        # 菜单 v7_selected 在 q1 -> down(q4)->down(q7)->right(q8 景深合成) -> ret -> down(各2张) -> ret
        u.keys(tag, ("m", "down", "down", "right", "ret", "down", "ret"), 2.2)
        wait_serial(ser, r" dsidle ", 120, pos_b3)
        time.sleep(2.5)
        u.keys(tag, ("spc:150",), 2.5)
        wait_serial(ser, r" dsend ", 240, pos_b3)
        print(f"[{time.time()-t0:.1f}s] Scene B3: post-BULB full 5-shot DOF stack finished; waiting dnclr + flush", flush=True)
        try:
            wait_serial(ser, r" dnclr ", 120, pos_b3)
            print(f"[{time.time()-t0:.1f}s] Scene B3: dnclr CONFIRMED!", flush=True)
        except RuntimeError:
            print(f"[{time.time()-t0:.1f}s] Scene B3: WARNING dnclr NOT seen!", flush=True)
        time.sleep(30)
    finally:
        stop_vm(boot, r, logf)
    sp.run(["mcopy", "-o", "-i", str(card) + "@@1048576", "::/DCIM/100MSDCF/*", str(r)], check=False)
    print(f"[{tag}] STRESS PHASE DONE elapsed={time.time()-t0:.1f}s", flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--phase", choices=("ui", "stress"), required=True)
    ap.add_argument("--so", default="build/vmR3/check/liba7r_menu_product_v21.so")
    args = ap.parse_args()
    if args.phase == "ui":
        run_ui_phase(args.tag, args.so)
    else:
        run_stress_phase(args.tag, args.so)


if __name__ == "__main__":
    main()
