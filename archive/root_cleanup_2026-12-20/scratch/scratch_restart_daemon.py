import os
import re
import subprocess
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

ps = ("Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | "
      "Where-Object { $_.CommandLine -like '*svc_daemon.py*' } | "
      "Select-Object -ExpandProperty ProcessId")
out = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True).stdout
for tok in out.split():
    if tok.isdigit():
        try:
            os.kill(int(tok), 9)
        except Exception:
            pass
time.sleep(2)
try:
    os.remove(svc_auto.LOCK)
except OSError:
    pass
svc_auto.restore_driver()
print('daemon', svc_auto.start_daemon())
time.sleep(1)
print('term', svc_auto.send('term on', 'term', 30))
