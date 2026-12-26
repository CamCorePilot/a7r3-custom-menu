"""WSL only. Start with the isolated list variant, rail=1 group=2 top=11."""
from pathlib import Path
import sys, time, tempfile, shutil
import emu_ui

def main(run):
    log = Path.home() / "emu" / ("run-" + run) / "serial.log"
    out = Path(__file__).resolve().parents[2] / "build" / ("bulb14-" + run)
    out.mkdir(exist_ok=True)
    def trace():
        return log.read_bytes().decode("utf8","replace")
    def press(key, expected, name):
        start = len(trace())
        emu_ui.keys(run,[key])
        for _ in range(45):
            if expected in trace()[start:]:
                break
            time.sleep(1)
        else:
            raise RuntimeError("No confirmation for "+key+" "+expected)
        time.sleep(4)
        with tempfile.TemporaryDirectory() as tmp:
            shot = str(Path(tmp)/name)
            print(emu_ui.shot(run,shot), flush=True)
            shutil.copy(shot,out/name)
    if " b14b 00000000 00000025 00000000" not in trace() or " b14s " in trace():
        raise RuntimeError("Expected fresh boot with stock window")
    try:
        if "--toggle" not in sys.argv:
            # Check the selected row visually before sending OK.
            press("m"," tpon ","before.png")
            return
        if not (out/"before.png").exists() or " tpon " not in trace(): raise RuntimeError("Open and verify list first")
        press("ret"," b14s 00000001 00000000 00000001","on.png")
        press("ret"," b14s 00000000 00000000 00000000","off.png")
    finally:
        shutil.copy(log,out/"serial.log")

if __name__=="__main__":
    main(sys.argv[1])

