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
print(svc_auto.send("sh! mount -t tmpfs -o size=6m,mode=0755 tmpfs /tmp_bt", "sh!", 20))
src = os.path.join(ROOT, "dumps", "deploy", "artifacts", "profile.debug").replace("\\", "/")
print(svc_auto.send('push "%s" /tmp_bt/pd' % src, "push", 30))
print(svc_auto.send("sh! cp /tmp_bt/pd /tmp/profile; chmod 0444 /tmp/profile", "sh!", 20))
print(svc_auto.send("sh! sync; reboot", "sh!", 15))
time.sleep(50)
