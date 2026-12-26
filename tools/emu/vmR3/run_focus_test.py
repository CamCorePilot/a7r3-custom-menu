"""一键运行带镜头距离反馈的景深包围测试，完成后干净停机并提取 full.log 与 DSC*.JPG"""
import os, re, shutil, signal, subprocess as sp, sys, time
from pathlib import Path

tag = sys.argv[1]
num = tag.replace("tbvm", "")
h = Path.home()
r = h / "emu" / f"run-{tag}"
shutil.rmtree(r, ignore_errors=True)
shutil.rmtree(h / "emu" / f"inputs-{tag}", ignore_errors=True)

env = dict(os.environ)
boot = sp.Popen(
    [sys.executable, "build/vmR3/bootMotor.py", tag],
    env=env,
    start_new_session=True,
    stdout=open(f"build/vmR3/{tag}.log", "wb"),
    stderr=sp.STDOUT,
)
drv = sp.Popen(
    [sys.executable, "build/vmR3/driveCenter2.py", tag, "press"],
    env=env,
    start_new_session=True,
    stdout=sp.PIPE,
    stderr=sp.STDOUT,
    text=True,
)
t0 = time.time()
dsend_wall = None
last_info = ""
try:
    while time.time() - t0 < 480:
        if boot.poll() is not None:
            break
        ser = r / "serial.log"
        if ser.exists():
            txt = ser.read_text(errors="replace")
            if " dsend " in txt and dsend_wall is None:
                dsend_wall = time.time()
                print(f"[{time.time()-t0:.1f}s] saw dsend!", flush=True)
            for l in txt.splitlines():
                if any(k in l for k in ("dsctr", "dspos", "dsret", "dswall", "dsend", "vmdist")):
                    last_info = l
        if dsend_wall is not None and time.time() - dsend_wall >= 60:
            print(f"[{time.time()-t0:.1f}s] stopping 60s after dsend", flush=True)
            break
        time.sleep(2)
finally:
    for p in (drv, boot):
        try:
            os.killpg(p.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    sp.run(["pkill", "-9", "-x", "qemu-vmmotor"], check=False)
    for p in (drv, boot):
        try:
            p.wait(timeout=5)
        except Exception:
            pass
    time.sleep(1)
    for sock in ("hmp.sock", "qt.sock"):
        (r / sock).unlink(missing_ok=True)
print(f"STOPPED elapsed={time.time()-t0:.1f}s dsend={dsend_wall is not None} last={last_info}", flush=True)
if drv.stdout:
    print("DRV:", drv.stdout.read().strip(), flush=True)
# 提取日志和卡文件
sp.run([sys.executable, "build/vmR3/extract.py", num], check=False)
