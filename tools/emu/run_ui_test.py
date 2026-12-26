#!/usr/bin/env python3
"""run_ui_test.py - boot the emulated A7R III (FW 3.10 on QEMU machine sony-a7m3) from a snapshot, drive the UI with keys,
save screenshots and check that OUR v7 quick page opens (MENU), moves (Down, Right) and closes (MENU). Run inside WSL (python3).

  python3 tools/emu/run_ui_test.py snapshot [--data inputs-a7r3-v7] [--name v7shoot] [--settle 25]
        once (~3 min): cold boot, wait for the camera UI and our module chain, HMP savevm, keep ~/emu/snap/NAME.qcow2
  python3 tools/emu/run_ui_test.py test [--name v7shoot] [--out DIR]
        ~1 min: resume the snapshot, MENU -> Down -> Right -> MENU, PNGs + contact sheet in DIR, PASS/FAIL, exit code 0 = PASS
  python3 tools/emu/run_ui_test.py keys [--name v7shoot] [--out DIR] KEY[:HOLD_MS] ...
        resume the snapshot, press the given keys (sendkey names: m = MENU, p = PLAY, ret, up, down, left, right), screenshot after each

The camera powers itself off after ~60 s of guest time without a key (OFF_BY_APO1; guest time runs ~0.1-0.3x of wall time), so every run
sends its first key right after the resume. Screenshots come from HMP screendump (PPM -> PNG, QEMU here has no libpng).
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu_ui  # noqa: E402

HOME = os.path.expanduser("~")
EMU = os.path.join(HOME, "emu")
SNAP = os.path.join(EMU, "snap")


def run_dir(run):
    return os.path.join(EMU, "run-" + run)


def start(run, data, snapshot=None, tag=None, timeout=1800):
    env = dict(os.environ, DATADIR=data)
    if snapshot:
        env.update(SNAPSHOT_OVERLAY=snapshot, LOADVM=tag)
    shutil.rmtree(run_dir(run), ignore_errors=True)
    proc = subprocess.Popen(["bash", os.path.join(HERE, "boot.sh"), run, str(timeout)], env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    sock = emu_ui.sock_path(run)
    for _ in range(240):
        if os.path.exists(sock) or proc.poll() is not None:
            break
        time.sleep(0.5)
    if not os.path.exists(sock):
        sys.exit("QEMU did not come up, see %s/run.out" % run_dir(run))
    time.sleep(2)
    return proc


def stop(run, proc):
    try:
        emu_ui.hmp(run, ["quit"], timeout=10)
    except Exception:
        pass
    try:
        proc.wait(timeout=20)
    except subprocess.TimeoutExpired:
        proc.kill()


def diff_frac(a, b):
    """fraction of pixels that differ between two PPM files"""
    _, _, pa = emu_ui.read_ppm(a)
    _, _, pb = emu_ui.read_ppm(b)
    n = min(len(pa), len(pb)) // 3
    diff = sum(1 for i in range(0, n * 3, 3) if pa[i:i + 3] != pb[i:i + 3])
    return diff / n


def wait_module_chain(run, timeout=400):
    """our module chain is up when the guest profile echoed the module's `hb` trace line from the serial log"""
    log = os.path.join(run_dir(run), "serial.log")
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            if b" hb " in open(log, "rb").read():
                return True
        except OSError:
            pass
        time.sleep(2)
    return False


def cmd_snapshot(a):
    run = "snapcold-" + a.name
    proc = start(run, a.data)
    try:
        print(emu_ui.wait_ui(run, 400))
        print("module chain up:", wait_module_chain(run))
        time.sleep(a.settle)  # the owner resumes the menu module ~1 s of guest time after hb
        print(emu_ui.hmp(run, ["savevm " + a.name], timeout=600))
    finally:
        stop(run, proc)
    os.makedirs(SNAP, exist_ok=True)
    shutil.copy(os.path.join(run_dir(run), "work", "emmc-overlay.qcow2"), os.path.join(SNAP, a.name + ".qcow2"))
    json.dump({"data": a.data, "tag": a.name}, open(os.path.join(SNAP, a.name + ".json"), "w"))
    print("snapshot kept:", os.path.join(SNAP, a.name + ".qcow2"))


def resume(a):
    meta = json.load(open(os.path.join(SNAP, a.name + ".json")))
    run = "test-%s-%d" % (a.name, int(time.time()))
    proc = start(run, meta["data"], os.path.join(SNAP, a.name + ".qcow2"), meta["tag"])
    out = a.out or os.path.join(HOME, "a7r3proj", "dumps", "emu", "shots", run)
    os.makedirs(out, exist_ok=True)
    time.sleep(a.settle_resume)
    return run, proc, out


def snap(run, out, name):
    f = os.path.join(out, name + ".png")
    print(emu_ui.shot(run, f))
    return f[:-4] + ".ppm"


def cmd_test(a):
    run, proc, out = resume(a)
    ok = {}
    try:
        s0 = snap(run, out, "0_shooting")
        emu_ui.keys(run, ["m"]); time.sleep(8)
        s1 = snap(run, out, "1_menu_page")
        emu_ui.keys(run, ["down"]); time.sleep(6)
        s2 = snap(run, out, "2_down")
        emu_ui.keys(run, ["right"]); time.sleep(6)
        s3 = snap(run, out, "3_right")
        emu_ui.keys(run, ["m"]); time.sleep(10)
        s4 = snap(run, out, "4_menu_closed")
        d01, d12, d23, d04, d14 = diff_frac(s0, s1), diff_frac(s1, s2), diff_frac(s2, s3), diff_frac(s0, s4), diff_frac(s1, s4)
        ok["MENU opens our page"] = d01 > 0.03
        ok["Down moves the selection"] = 0.0005 < d12 < 0.2
        ok["Right moves the selection"] = 0.0005 < d23 < 0.2
        # the closed screen equals the first shooting screen up to blinking items (NO CARD, shutter value): ~1 % of the pixels
        ok["MENU closes it again"] = d14 > 0.1 and d04 < 0.03
        print("pixel diffs: shooting->page %.4f, down %.4f, right %.4f, shooting->closed %.4f, page->closed %.4f" % (d01, d12, d23, d04, d14))
        print(emu_ui.montage(os.path.join(out, "sequence.png"), [s0, s1, s2, s3, s4]))
    finally:
        stop(run, proc)
    for k, v in ok.items():
        print("%-28s %s" % (k, "PASS" if v else "FAIL"))
    print("screenshots:", out)
    sys.exit(0 if ok and all(ok.values()) else 1)


def cmd_keys(a):
    run, proc, out = resume(a)
    try:
        snap(run, out, "00_start")
        for i, k in enumerate(a.keys, 1):
            if k.startswith("wait:"):   # no key, just let the (slow) guest clock run: wait:SECONDS
                time.sleep(float(k[5:]))
            else:
                emu_ui.keys(run, [k]); time.sleep(8)
            snap(run, out, "%02d_%s" % (i, k.replace(":", "_")))
    finally:
        stop(run, proc)
    print("screenshots:", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot"); s.add_argument("--data", default="inputs-a7r3-v7"); s.add_argument("--name", default="v7shoot")
    s.add_argument("--settle", type=int, default=25); s.set_defaults(f=cmd_snapshot)
    for nm, f in (("test", cmd_test), ("keys", cmd_keys)):
        t = sub.add_parser(nm); t.add_argument("--name", default="v7shoot"); t.add_argument("--out"); t.add_argument("--settle-resume", type=int, default=6)
        if nm == "keys":
            t.add_argument("keys", nargs="+")
        t.set_defaults(f=f)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
