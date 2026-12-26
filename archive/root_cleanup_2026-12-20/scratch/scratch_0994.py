import ctypes
import re
import sys
import time

sys.path.insert(0, r'tools\svc')
import senser_session as s
import winusb_backend

VID = 0x054C
PID = 0x0994
path = s.device_path(VID, PID)
print('path', path)
try:
    be, drv = winusb_backend.open_camera(path)
    print('opened backend')
except Exception as e:
    print('open failed:', type(e).__name__, str(e)[:160])
    raise SystemExit(0)

try:
    cam = s.Senser(be, drv)
    cam.setTerminalEnable(False)
    cam.setTerminalEnable(True)
    time.sleep(0.3)
    print('term on ok')
    r = s.Senser.run(cam, 'echo alive', timeout=12) if hasattr(s.Senser, 'run') else None
    print('run:', r)
    cam.close()
except Exception as e:
    print('senser failed:', type(e).__name__, str(e)[:200])
