import os
import sys
import time

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import senser_session  # noqa: E402

try:
    senser_session.unbind()
    print("unbound")
except Exception as exc:  # noqa: BLE001
    print("unbind failed", exc)
time.sleep(3)
os.system('cmd /c "cd /d %s && .venv\\Scripts\\python.exe tools\\svc\\svc_daemon.py --mode msc --work dumps\\s1"' % ROOT.replace("/", "\\"))
