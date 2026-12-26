"""运行 tbvm73 距离扫描：等 serial.log 出现 6 条 vmdist 后立刻干净终止进程组"""
import os, re, signal, subprocess as sp, sys, time
from pathlib import Path

tag = sys.argv[1]
want = int(sys.argv[2]) if len(sys.argv) > 2 else 6
h = Path.home()
r = h / "emu" / f"run-{tag}"
log_path = r / "serial.log"
env = dict(os.environ)
env.update(VM_DIST_SCAN="1", VM_LIMIT="1", VM_DIST_F07="8", R3_LAB_SCALE="4")

proc = sp.Popen(
    [sys.executable, "build/vmR3/bootMotor.py", tag],
    env=env,
    start_new_session=True,
    stdout=open(f"build/vmR3/{tag}.log", "wb"),
    stderr=sp.STDOUT,
)
try:
    t0 = time.time()
    seen = 0
    while time.time() - t0 < 260:
        if proc.poll() is not None:
            break
        if log_path.exists():
            txt = log_path.read_text(errors="replace")
            lines = [l for l in txt.splitlines() if " vmdist " in l]
            if len(lines) != seen:
                seen = len(lines)
                print(f"[{time.time()-t0:.1f}s] {lines[-1]}", flush=True)
            if seen >= want:
                break
        time.sleep(2)
finally:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    proc.wait(timeout=5)
print(f"DONE seen={seen} elapsed={time.time()-t0:.1f}s")
