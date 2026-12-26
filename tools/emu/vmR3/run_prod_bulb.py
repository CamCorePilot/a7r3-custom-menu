"""无探针最新正式包定时 B 门全链路 UI 回归（使用 /tmp/a7r_quick.bin QK01）：
1. q0=188(优先卡槽), q1=180(转盘设置 pm=144), q2=209(定时B门)
2. 真实菜单按键切插槽2并互换转盘，退出菜单后用 TPU ch=1 拨 M 档快门到 BULB
3. 重新开菜单选「定时B门 -> 45秒」，退出菜单后按快门启动曝光，10s 后二次按下取消
4. 等待释放与落卡，导出 DSC*.JPG 与截图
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
        if ser.exists() and re.search(pattern, read_from(ser, start_pos)):
            return read_from(ser, start_pos)
        time.sleep(1)
    raise RuntimeError(f"timeout waiting for {pattern}")


def serial_len(ser: Path) -> int:
    return ser.stat().st_size if ser.exists() else 0


def make_quick_bin(dst: Path):
    txt = Path("src/v82/menu-ui/v7_menu_data.c").read_text(encoding="utf-8")
    im = re.search(r"v7_item_id\[.*?\]\s*=\s*\{(.*?)\};", txt, re.S)
    ids = [int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]+", im.group(1))]
    idxs = [188, 180, 209, 2, 1, 3, 45, 40, 21]
    body = b"QK01" + b"".join(struct.pack("<I", ids[i]) for i in idxs)
    h = 0x811C9DC5
    for b in body:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    dst.write_bytes(body + struct.pack("<I", h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--so", default="build/vmR3/check/liba7r_menu_product_v21.so")
    ap.add_argument("--cancel-s", type=float, default=1.0)
    ap.add_argument("--flush-s", type=int, default=180)
    args = ap.parse_args()

    h = Path.home(); e = h / "emu"; r = e / ("run-" + args.tag)
    shutil.rmtree(r, ignore_errors=True)
    shutil.rmtree(e / ("inputs-" + args.tag), ignore_errors=True)
    r.mkdir(); (r / "work").mkdir()

    so_dst = e / "probe_module" / (args.tag + ".so")
    shutil.copyfile(args.so, so_dst)
    print(f"[{args.tag}] so={args.so} sha256={hashlib.sha256(so_dst.read_bytes()).hexdigest()}", flush=True)
    sp.run(["bash", "tools/emu/make_v7_inputs.sh", "inputs-" + args.tag], env=dict(os.environ, MENU=str(so_dst)), check=True)
    pr = r / "profile"
    pr.write_text(Path("tools/emu/guest_profile.sh").read_text().replace("tail -n 14", "tail -n 220"))
    sp.run(["mcopy", "-o", "-i", str(e / ("inputs-" + args.tag) / "emmc.img") + "@@188743680", str(pr), "::profile"], check=True)
    qbin = r / "a7r_quick.bin"
    make_quick_bin(qbin)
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
        TIMEOUT="1200",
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
    env.update(RM3_FOCUSLOG="1", SUBMICRO_LENS_POWER="1", VM_ENCODER="1", VM_SCALE="4", VM_LIMIT="1", VM_SYNC_SEQ="3", VM_DIST="1", VM_DIST_BASE="288", VM_DIST_DIV="1", VM_DIST_F07="9")

    logf = (r / "run.out").open("wb")
    boot = sp.Popen(["bash", str(script)], cwd=q, env=env, start_new_session=True, stdout=logf, stderr=sp.STDOUT)
    t0 = time.time()
    ser = r / "serial.log"
    try:
        wait_serial(ser, r"\[\s*(?:2[1-9]|[3-9]\d)\.", 300)
        print(f"[{time.time()-t0:.1f}s] booted", flush=True)
        # 开菜单 -> q0 插槽2 -> q1 转盘互换(pm 144=0) -> m 退出
        u.keys(args.tag, ("m", "ret", "right", "ret", "m"), 2.2)
        wait_serial(ser, r" pmw 000000b3 00000090 00000000 ", 60)
        time.sleep(5)
        sp.run([sys.executable, "build/vmR3/wheel.py", args.tag, "1,-4,17,270"], check=True)
        time.sleep(6)
        u.shot(args.tag, str(r / "after_bulb_dial.png"))

        # 重开菜单(v7_selected 保持 1=q1) -> right 到 q2(定时B门) -> ret -> down(45秒) -> ret
        pos_tb = serial_len(ser)
        u.keys(args.tag, ("m", "right", "ret", "down", "ret"), 2.2)
        wait_serial(ser, r" tbm 00000001 00000002 ", 90, pos_tb)
        print(f"[{time.time()-t0:.1f}s] timed bulb 45s armed", flush=True)
        u.keys(args.tag, ("m",), 2.2)
        time.sleep(4)
        u.shot(args.tag, str(r / "after_tb_arm.png"))
        u.keys(args.tag, ("spc:150",), 3.0)
        wait_serial(ser, r" tbpr 00000000 00000003 ", 90, pos_tb)
        print(f"[{time.time()-t0:.1f}s] exposing; waiting {args.cancel_s}s then cancel", flush=True)
        time.sleep(args.cancel_s)
        u.keys(args.tag, ("spc:150",), 3.0)
        wait_serial(ser, r" tbrr ", 180, pos_tb)
        print(f"[{time.time()-t0:.1f}s] release seen; waiting {args.flush_s}s card flush", flush=True)
        time.sleep(args.flush_s)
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
    sp.run(["mcopy", "-o", "-i", str(card) + "@@1048576", "::/DCIM/100MSDCF/DSC*", str(r)], check=False)
    print(f"[{args.tag}] STOPPED elapsed={time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
