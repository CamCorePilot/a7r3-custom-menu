import os
import sys
import time

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import svc_auto  # noqa: E402

os.makedirs(svc_auto.WORK, exist_ok=True)
if not svc_auto.in_service_mode():
    svc_auto.restore_driver()
print("daemon", svc_auto.start_daemon())
time.sleep(2)
print(svc_auto.send("term on", "term", 20))
cmds = [
    'sh! cat /proc/mounts | grep " /usr "',
    'sh! ls -l /tmp/a7r3-startup-full-v14 2>/dev/null; ls -l /tmp/a7r-* 2>/dev/null',
    'sh! grep -c liba7r /proc/self/maps',
]
for c in cmds:
    print(c, "=>", svc_auto.send(c, "sh!", 25))
