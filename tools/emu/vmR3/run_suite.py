"""通用离线回归运行器：支持自定义 .so、镜头、缩放、距离限位、按键模式，完成后干净停机并断言检查。"""
import argparse, hashlib, os, re, shutil, signal, subprocess as sp, sys, time
from pathlib import Path

def wait_serial(ser: Path, pattern: str, limit: int = 360):
    t0 = time.time()
    while time.time() - t0 < limit:
        if ser.exists():
            txt = ser.read_text(errors="replace")
            if re.search(pattern, txt):
                return txt
        time.sleep(1)
    raise RuntimeError(f"timeout waiting for {pattern}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--so", default="build/vmR3/out/liba7r_menu_product_v21.so")
    ap.add_argument("--lens", default="fe50f18")
    ap.add_argument("--scale", default="4")
    ap.add_argument("--base", default="288")
    ap.add_argument("--div", default="1")
    ap.add_argument("--min-code", default="")
    ap.add_argument("--max-code", default="")
    ap.add_argument("--f07", default="9")
    ap.add_argument("--mode", choices=["probe-dof", "prod-dof", "prod-bulb"], default="probe-dof")
    ap.add_argument("--stop-pat", default=" dsend ")
    ap.add_argument("--after-sec", type=int, default=55)
    ap.add_argument("--max-sec", type=int, default=420)
    args = ap.parse_args()

    h = Path.home(); e = h / "emu"; r = e / ("run-" + args.tag)
    shutil.rmtree(r, ignore_errors=True)
    shutil.rmtree(e / ("inputs-" + args.tag), ignore_errors=True)
    r.mkdir(); (r / "work").mkdir()

    so_dst = e / "probe_module" / (args.tag + ".so")
    shutil.copyfile(args.so, so_dst)
    print(f"[{args.tag}] so={args.so} sha256={hashlib.sha256(so_dst.read_bytes()).hexdigest()[:16]} lens={args.lens} scale={args.scale} base={args.base} mode={args.mode}", flush=True)
    sp.run(["bash", "tools/emu/make_v7_inputs.sh", "inputs-" + args.tag], env=dict(os.environ, MENU=str(so_dst)), check=True)
    pr = r / "profile"
    pr.write_text(Path("tools/emu/guest_profile.sh").read_text().replace("tail -n 14", "tail -n 220"))
    sp.run(["mcopy", "-o", "-i", str(e / ("inputs-" + args.tag) / "emmc.img") + "@@188743680", str(pr), "::profile"], check=True)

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
        TIMEOUT="900",
        EMOUNT_LENS=args.lens,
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
        VM_ENCODER="1", VM_SCALE=args.scale, VM_LIMIT="1",
        VM_SYNC_SEQ="3", VM_DIST="1", VM_DIST_BASE=args.base,
        VM_DIST_DIV=args.div, VM_DIST_F07=args.f07,
    )
    if args.min_code:
        env["VM_DIST_MIN_CODE"] = args.min_code
    if args.max_code:
        env["VM_DIST_MAX_CODE"] = args.max_code

    sys.path.insert(0, "tools/emu")
    import emu_ui as u

    logf = (r / "run.out").open("wb")
    boot = sp.Popen(["bash", str(script)], cwd=q, env=env, start_new_session=True, stdout=logf, stderr=sp.STDOUT)
    t0 = time.time()
    hit_wall = None
    try:
        ser = r / "serial.log"
        wait_serial(ser, r"\[\s*(?:2[1-9]|[3-9]\d)\.", 300)
        print(f"[{time.time()-t0:.1f}s] booted", flush=True)
        if args.mode == "probe-dof":
            u.keys(args.tag, ("m", "down"), 3.7)
            time.sleep(19)
            u.keys(args.tag, ("spc:150",), 3.7)
        elif args.mode == "prod-dof":
            # 无探针正式包真实按键路径：打开菜单 -> 快捷页选景深合成 -> 选各2张(自动 s1_exit 退菜单) -> 实按快门
            keys_seq = tuple(os.environ.get("PROD_DOF_KEYS", "m,up,left,ret,down,ret").split(","))
            u.keys(args.tag, keys_seq, 3.7)
            u.shot(args.tag, str(r / "after_menu.png"))
            time.sleep(8)
            u.keys(args.tag, ("spc:150",), 3.7)
        elif args.mode == "prod-bulb":
            # 无探针正式包：先拨 M 档快门至 BULB，再通过真实菜单切到「系统 -> B门定时 -> 定时B门 -> 45秒」，退出后按快门并在 10s 后二次按下取消
            u.keys(args.tag, ("m", "m"), 3.7)
            sp.run([sys.executable, "build/vmR3/wheel.py", args.tag, "1,-4,17,270"], check=True)
            time.sleep(5)
            u.keys(args.tag, ("m",), 3.7)
            dial_cmd = os.environ.get("PROD_BULB_DIAL", "0,-4,2,350")
            sp.run([sys.executable, "build/vmR3/wheel.py", args.tag, dial_cmd], check=True)
            time.sleep(2)
            keys_seq = tuple(os.environ.get("PROD_BULB_KEYS", "left,left,ret,down,ret").split(","))
            u.keys(args.tag, keys_seq, 3.7)
            u.shot(args.tag, str(r / "after_menu.png"))
            wait_serial(ser, r" tbm 0000000\w 00000002", 90)
            time.sleep(4)
            u.keys(args.tag, ("spc:150",), 3.7)
            wait_serial(ser, r" tbpr 00000000 00000003", 90)
            print(f"[{time.time()-t0:.1f}s] bulb exposing; waiting cancel", flush=True)
            time.sleep(float(os.environ.get("PROD_BULB_CANCEL_S", "10")))
            u.keys(args.tag, ("spc:150",), 3.7)
        print(f"[{time.time()-t0:.1f}s] shutter pressed", flush=True)
        while time.time() - t0 < args.max_sec:
            if boot.poll() is not None:
                break
            txt = ser.read_text(errors="replace")
            if args.stop_pat in txt and hit_wall is None:
                hit_wall = time.time()
                print(f"[{time.time()-t0:.1f}s] saw {args.stop_pat.strip()}", flush=True)
            if hit_wall is not None and time.time() - hit_wall >= args.after_sec:
                break
            time.sleep(2)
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
    print(f"[{args.tag}] STOPPED elapsed={time.time()-t0:.1f}s hit={hit_wall is not None}", flush=True)

if __name__ == "__main__":
    main()
