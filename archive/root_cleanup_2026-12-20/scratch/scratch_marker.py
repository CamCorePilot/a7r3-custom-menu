import os
import sys
import time

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import svc_auto  # noqa: E402

os.makedirs(svc_auto.WORK, exist_ok=True)
print("service mode:", svc_auto.in_service_mode())
print("daemon:", svc_auto.start_daemon())
time.sleep(2)
print(svc_auto.send("term on", "term", 20))
print(svc_auto.send("sh! cat /tmp/bootmark; echo RC=$?; ls -l /tmp/profile", "sh!", 30))
