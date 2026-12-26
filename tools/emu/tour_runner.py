#!/usr/bin/env python3
"""tour_runner.py NAME OUTDIR FIRST LAST   (run in WSL, needs the snapshot NAME of a tour build, see dumps/emu/diagbuild/make_tour_diag.py)
One QEMU instance; for every name index k in FIRST..LAST (1-based): restore the snapshot (HMP loadvm), MENU (our page), Left x (k-1)//10 and Up x (k-1)%10 to skip to the
k-th name, Right (open it), wait, screenshot OUTDIR/kk.png. No page has to be closed: the next round starts from the snapshot again."""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import emu_ui  # noqa: E402
import run_ui_test as r  # noqa: E402

name, out, first, last = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
meta = json.load(open(os.path.join(r.SNAP, name + ".json")))
run = "tour-%s-%d" % (name, int(time.time()))
proc = r.start(run, meta["data"], os.path.join(r.SNAP, name + ".qcow2"), meta["tag"])
os.makedirs(out, exist_ok=True)
time.sleep(6)
try:
    for k in range(first, last + 1):
        if k > first:
            emu_ui.hmp(run, ["loadvm " + meta["tag"]], timeout=180)
            time.sleep(4)
        emu_ui.keys(run, ["m"], pause=0.5)
        time.sleep(7)
        idx = k - 1
        emu_ui.keys(run, ["left:120"] * (idx // 10) + ["up:120"] * (idx % 10), pause=0.35)
        emu_ui.keys(run, ["right"], pause=0.5)
        time.sleep(7)
        r.snap(run, out, "%02d" % k)
finally:
    r.stop(run, proc)
print("done", out)
