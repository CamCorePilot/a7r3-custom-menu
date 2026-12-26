import os
import sys
import time

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import svc_auto  # noqa: E402

for _ in range(40):
    if not svc_auto.in_service_mode():
        break
    time.sleep(4)
svc_auto.restore_driver()
print("daemon", svc_auto.start_daemon())
time.sleep(2)
print(svc_auto.send("term on", "term", 20))
for c in [
    "sh! ls -l /usr/lib/libIMDB.so",
    "sh! ls -l /tmp/a7r3-startup-full-v14",
    "sh! grep -c liba7r /proc/158/maps",
    "sh! grep -c a7r3-startup /proc/158/maps",
]:
    print(c, "=>", svc_auto.send(c, "sh!", 25))
