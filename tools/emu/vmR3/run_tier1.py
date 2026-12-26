"""第 1 档无探针正式包离线回归套件（使用现有 qemu-vmmotor + build/vmR3/check/liba7r_menu_product_v21.so）：
- --case tb-edge   : 互斥(dbbulb) + 自定义1s到点自动释放(落卡验证EXIF=1s) + 切S档触发tbdis
- --case dof-name  : 景深命名(DOF) + 景深合成(各2张)，验证 dninit/dnmode/dnmax/dnhit/dnclr 与落卡文件名
- --case raw14     : 照片格式=RAW, 长曝光降噪=关, RAW类型=未压缩，对比 长曝14位RAW=关/开 两张 1s B门 ARW 落卡
- --case tb-timeout: M/BULB 待命后保持唤醒超过 120s 来宾时间，验证 tbdis 超时自动解除
"""
import argparse, hashlib, os, re, shutil, signal, struct, subprocess as sp, sys, time
from pathlib import Path

sys.path.insert(0, "tools/emu")
import emu_ui as u


def read_from(ser: Path, start_pos: int = 0) -> str:
    return ser.read_bytes()[start_pos:].decode("utf-8", errors="replace") if ser.exists() else ""


def wait_serial(ser: Path, pattern: str, limit: int = 360, start_pos: int = 0) -> str:
    t0 = time.time()
    while time.time() - t0 < limit:
        if ser.exists():
            txt = read_from(ser, start_pos)
            if re.search(pattern, txt):
                return txt
        time.sleep(1)
    raise RuntimeError(f"timeout waiting for {pattern}")


def serial_len(ser: Path) -> int:
    return ser.stat().st_size if ser.exists() else 0


def make_quick_bin(dst: Path, idxs: list[int]):
    """按 src/v82/menu-ui/quick_edit.c 格式生成合法 QK01 /tmp/a7r_quick.bin。"""
    assert len(idxs) == 9 and len(set(idxs)) == 9
    txt = Path("src/v82/menu-ui/v7_menu_data.c").read_text(encoding="utf-8")
    im = re.search(r"v7_item_id\[.*?\]\s*=\s*\{(.*?)\};", txt, re.S)
    ids = [int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]+", im.group(1))]
    body = b"QK01" + b"".join(struct.pack("<I", ids[i]) for i in idxs)
    h = 0x811C9DC5
    for b in body:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    dst.write_bytes(body + struct.pack("<I", h))


def wheel(tag: str, ch: int, step: int, count: int, delay: int = 270):
    sp.run([sys.executable, "build/vmR3/wheel.py", tag, f"{ch},{step},{count},{delay}"], check=True)


def guest_uptime_s(ser: Path) -> float:
    txt = read_from(ser, 0)
    ms = re.findall(r"up=(\d+\.\d+)", txt)
    return float(ms[-1]) if ms else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--case", choices=["tb-edge", "dof-name", "raw14", "raw14-on", "tb-timeout"], required=True)
    ap.add_argument("--so", default="build/vmR3/check/liba7r_menu_product_v21.so")
    args = ap.parse_args()

    quick_map = {
        "tb-edge":    [188, 180, 209, 2, 1, 3, 45, 40, 21],
        "tb-timeout": [188, 180, 209, 2, 1, 3, 45, 40, 21],
        "dof-name":   [188, 212, 113, 2, 1, 3, 45, 40, 21],
        "raw14":      [188, 180, 209, 28, 31, 35, 39, 40, 21],
        "raw14-on":   [188, 180, 209, 28, 31, 35, 39, 40, 21],
    }

    h = Path.home(); e = h / "emu"; r = e / ("run-" + args.tag)
    shutil.rmtree(r, ignore_errors=True)
    shutil.rmtree(e / ("inputs-" + args.tag), ignore_errors=True)
    r.mkdir(); (r / "work").mkdir()

    so_dst = e / "probe_module" / (args.tag + ".so")
    shutil.copyfile(args.so, so_dst)
    print(f"[{args.tag}] case={args.case} so={args.so} sha256={hashlib.sha256(so_dst.read_bytes()).hexdigest()}", flush=True)
    sp.run(["bash", "tools/emu/make_v7_inputs.sh", "inputs-" + args.tag], env=dict(os.environ, MENU=str(so_dst)), check=True)
    pr = r / "profile"
    pr.write_text(Path("tools/emu/guest_profile.sh").read_text().replace("tail -n 14", "tail -n 220"))
    sp.run(["mcopy", "-o", "-i", str(e / ("inputs-" + args.tag) / "emmc.img") + "@@188743680", str(pr), "::profile"], check=True)
    qbin = r / "a7r_quick.bin"
    make_quick_bin(qbin, quick_map[args.case])
    sp.run(["mcopy", "-o", "-i", str(e / ("inputs-" + args.tag) / "emmc.img") + "@@188743680", str(qbin), "::a7r_quick.bin"], check=True)

    q = h / "prism-research/emulators/qemu-a6400"
    script = q / ("vm-" + args.tag + ".sh")
    script.write_text((q / "run-a7r3.sh").read_text().replace("$Q/build/qemu-system-arm", "$Q/build/qemu-vmmotor"))
    card = r / "card.img"
    sp.run(["cp", "--sparse=always", e / "run-fx241/card.img", card], check=True)

    env = dict(
        os.environ,
        A6400_PACKAGED_DATA_DIR=str(e / ("inputs-" + args.tag)),
        RECIPE="ilce_7m3",
        RUN_DIR=str(r / "work"),
        SERIAL="file:" + str(r / "serial.log"),
        TIMEOUT="1800",
        EMOUNT_LENS="fe50f18",
        PCIE_CARD_READER="0",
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

    logf = (r / "run.out").open("wb")
    boot = sp.Popen(["bash", str(script)], cwd=q, env=env, start_new_session=True, stdout=logf, stderr=sp.STDOUT)
    t0 = time.time()
    ser = r / "serial.log"
    try:
        wait_serial(ser, r"\[\s*(?:2[1-9]|[3-9]\d)\.", 300)
        print(f"[{time.time()-t0:.1f}s] booted", flush=True)

        if args.case == "tb-edge":
            # q0 插槽2 -> q1 转盘互换(pm 144=0) -> m 退菜单
            u.keys(args.tag, ("m", "ret", "right", "ret", "m"), 2.2)
            wait_serial(ser, r" pmw 000000b3 00000090 00000000 ", 60)
            wheel(args.tag, 1, -4, 17, 270)
            time.sleep(5)
            # 开菜单(光标在q1) -> right 到 q2(定时B门) -> ret -> up(绕到9=自定义,默认1s) -> ret
            pos = serial_len(ser)
            u.keys(args.tag, ("m", "right", "ret", "up", "ret"), 2.2)
            wait_serial(ser, r" tbm 00000009 00000002 00000001 ", 90, pos)
            print(f"[{time.time()-t0:.1f}s] custom 1s armed", flush=True)
            # 互斥测试：当前光标在 q2 -> up 到 q8(景深合成) -> ret -> down -> ret，应触发 dbbulb 且保持待命
            pos_mx = serial_len(ser)
            u.keys(args.tag, ("up", "ret", "down", "ret"), 2.2)
            wait_serial(ser, r" dbbulb ", 60, pos_mx)
            print(f"[{time.time()-t0:.1f}s] mutex dbbulb verified", flush=True)
            # 退出菜单，实按快门触发 1s 到点自动释放（不按第二次）
            u.keys(args.tag, ("m",), 2.2)
            time.sleep(3)
            pos_ex = serial_len(ser)
            u.keys(args.tag, ("spc:150",), 3.0)
            wait_serial(ser, r" tbpr 00000000 00000003 ", 90, pos_ex)
            wait_serial(ser, r" tbrr 00000000 00000000 ", 90, pos_ex)
            print(f"[{time.time()-t0:.1f}s] auto-release 1s verified; waiting card flush", flush=True)
            time.sleep(100)
            # 重新进入菜单(光标保留在q8) -> down 到 q2(定时B门) -> ret -> up(自定义1s) -> ret -> m 退菜单
            pos_dis = serial_len(ser)
            u.keys(args.tag, ("m", "down", "ret", "up", "ret", "m"), 2.2)
            wait_serial(ser, r" tbm 00000009 00000002 00000001 ", 90, pos_dis)
            time.sleep(3)
            # 切模式盘 M(pos 7, key 4) -> S(pos 8, key 3)，断言 tbdis 自动解除
            u.keys(args.tag, ("3",), 2.5)
            wait_serial(ser, r" tbdis ", 90, pos_dis)
            print(f"[{time.time()-t0:.1f}s] M->S tbdis verified", flush=True)
            time.sleep(15)

        elif args.case == "tb-timeout":
            u.keys(args.tag, ("m", "ret", "right", "ret", "m"), 2.2)
            wait_serial(ser, r" pmw 000000b3 00000090 00000000 ", 60)
            wheel(args.tag, 1, -4, 17, 270)
            time.sleep(5)
            pos = serial_len(ser)
            u.keys(args.tag, ("m", "right", "ret", "up", "ret", "m"), 2.2)
            wait_serial(ser, r" tbm 00000009 00000002 00000001 ", 90, pos)
            g0 = guest_uptime_s(ser)
            print(f"[{time.time()-t0:.1f}s] armed at guest up={g0:.1f}s; keeping awake until tbdis (>120s guest)", flush=True)
            # 每 45s 墙钟轻开关一次菜单保持不黑屏休眠（不按快门、不重设）
            while time.time() - t0 < 950:
                if " tbdis " in read_from(ser, pos):
                    print(f"[{time.time()-t0:.1f}s] 120s timeout tbdis seen at guest up={guest_uptime_s(ser):.1f}s", flush=True)
                    break
                time.sleep(35)
                u.keys(args.tag, ("m", "m"), 2.2)
            else:
                raise RuntimeError("timeout waiting for 120s tbdis")
            time.sleep(15)

        elif args.case == "dof-name":
            # 先留足 4s 给镜头完成上电握手；q0 插槽2 -> right q1 景深命名(0=关 -> 1=DOF) -> up q7 -> right q8 景深合成 -> ret -> down -> ret (各2张)
            time.sleep(4)
            pos = serial_len(ser)
            u.keys(args.tag, ("m", "ret", "right", "ret", "up", "right", "ret", "down", "ret"), 2.0)
            wait_serial(ser, r" dsidle ", 120, pos)
            print(f"[{time.time()-t0:.1f}s] dof-name armed", flush=True)
            time.sleep(4)
            u.shot(args.tag, str(r / "after_dof_name_arm.png"))
            u.keys(args.tag, ("spc:150",), 3.0)
            wait_serial(ser, r" dsend ", 240, pos)
            print(f"[{time.time()-t0:.1f}s] dof dsend seen; waiting 45s then shooting 1 normal frame to prove prefix restore", flush=True)
            time.sleep(45)
            u.keys(args.tag, ("spc:150",), 3.0)
            time.sleep(70)
            u.shot(args.tag, str(r / "after_dof_name_done.png"))

        elif args.case == "raw14":
            # q0=187(插槽2), q1=179(转盘互换), q2=210(定时B门), q3=26(照片格式), q4=29(长曝降噪), q5=33(RAW类型), q6=38(14位)
            u.keys(args.tag, ("m", "ret", "right", "ret", "m"), 2.2)
            wait_serial(ser, r" pmw 000000b3 00000090 00000000 ", 60)
            wheel(args.tag, 1, -4, 17, 270)
            time.sleep(5)
            # 对照组（14位=关）：q1->down q4(长曝降噪->关)->right q5(RAW类型->未压缩)->right q3(照片格式->RAW)->up q0->left q2(定时B门 自定义1s)
            pos1 = serial_len(ser)
            u.keys(args.tag, ("m", "down", "ret", "right", "ret", "right", "ret", "up", "left", "ret", "up", "ret"), 2.2)
            wait_serial(ser, r" tbm 00000009 00000002 00000001 ", 90, pos1)
            u.keys(args.tag, ("m",), 2.2)
            time.sleep(3)
            u.shot(args.tag, str(r / "after_raw_off_arm.png"))
            u.keys(args.tag, ("spc:150",), 3.0)
            wait_serial(ser, r" tbpr 00000000 00000003 ", 90, pos1)
            wait_serial(ser, r" tbrr 00000000 00000000 ", 90, pos1)
            print(f"[{time.time()-t0:.1f}s] RAW14=OFF 1s released; waiting 150s flush", flush=True)
            time.sleep(150)
            # 实验组（14位=开）：重开菜单(光标在q2)->up q8->right q6(14位=开)->down q0->left q2(定时B门 自定义1s)->m
            pos2 = serial_len(ser)
            u.keys(args.tag, ("m", "up", "right", "ret", "down", "left", "ret", "up", "ret"), 2.2)
            wait_serial(ser, r" b14s 00000001 00000000 00000001 ", 90, pos2)
            wait_serial(ser, r" tbm 00000009 00000002 00000001 ", 90, pos2)
            u.keys(args.tag, ("m",), 2.2)
            time.sleep(3)
            u.shot(args.tag, str(r / "after_raw_on_arm.png"))
            u.keys(args.tag, ("spc:150",), 3.0)
            wait_serial(ser, r" tbpr 00000000 00000003 ", 90, pos2)
            wait_serial(ser, r" tbrr 00000000 00000000 ", 90, pos2)
            print(f"[{time.time()-t0:.1f}s] RAW14=ON 1s released; waiting 150s flush", flush=True)
            time.sleep(150)

        elif args.case == "raw14-on":
            # 独立运行：先切插槽2+转盘互换+拨BULB，再一次设 长曝降噪=关 / RAW类型=未压缩 / 照片格式=RAW / 长曝14位RAW=开 / 定时B门=自定义1s
            u.keys(args.tag, ("m", "ret", "right", "ret", "m"), 2.2)
            wait_serial(ser, r" pmw 000000b3 00000090 00000000 ", 60)
            wheel(args.tag, 1, -4, 17, 270)
            time.sleep(5)
            # q1->down q4(降噪关)->right q5(未压缩)->right q3(RAW)->down q6(14位开)->down q0->left q2(定时B门 自定义1s)->m
            pos = serial_len(ser)
            u.keys(args.tag, ("m", "down", "ret", "right", "ret", "right", "ret", "down", "ret", "down", "left", "ret", "up", "ret"), 2.2)
            wait_serial(ser, r" b14s 00000001 00000000 00000001 ", 90, pos)
            wait_serial(ser, r" tbm 00000009 00000002 00000001 ", 90, pos)
            u.keys(args.tag, ("m",), 2.2)
            time.sleep(3)
            u.shot(args.tag, str(r / "after_raw_on_arm.png"))
            u.keys(args.tag, ("spc:150",), 3.0)
            wait_serial(ser, r" tbpr 00000000 00000003 ", 90, pos)
            wait_serial(ser, r" tbrr 00000000 00000000 ", 90, pos)
            print(f"[{time.time()-t0:.1f}s] RAW14=ON 1s released; waiting 150s flush", flush=True)
            time.sleep(150)
    finally:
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
    sp.run(["mcopy", "-o", "-i", str(card) + "@@1048576", "::/DCIM/100MSDCF/*", str(r)], check=False)
    print(f"[{args.tag}] STOPPED elapsed={time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
