import os
import sys
import time

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import svc_auto  # noqa: E402

os.makedirs(svc_auto.WORK, exist_ok=True)
for _ in range(30):
    if not svc_auto.in_service_mode():
        break
    time.sleep(4)
print("service mode:", svc_auto.in_service_mode())
svc_auto.restore_driver()
print("daemon", svc_auto.start_daemon())
time.sleep(2)
print(svc_auto.send("term on", "term", 20))
for c in ["sh! ls /usr/lib | grep IMDB", "sh! ls -l /usr/lib/libIMDB.so", "sh! cat /proc/sys/kernel/random/boot_id"]:
    print(c, "=>", svc_auto.send(c, "sh!", 25))
