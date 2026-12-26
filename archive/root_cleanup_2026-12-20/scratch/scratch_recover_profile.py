import os
import sys
import time

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import svc_auto  # noqa: E402

os.makedirs(svc_auto.WORK, exist_ok=True)
for pid in []:
    pass
print("service mode:", svc_auto.in_service_mode())
if not svc_auto.in_service_mode():
    svc_auto.restore_driver()
print("daemon:", svc_auto.start_daemon())
time.sleep(2)
print("term:", svc_auto.send("term on", "term", 20))
time.sleep(1)
src = os.path.join(ROOT, "dumps", "deploy", "artifacts", "profile").replace("\\", "/")
line = svc_auto.send('push "%s" /tmp/profile' % src, "push", 40)
print("push:", line)
line = svc_auto.send('pull /tmp/profile "C:/Deepseek document/a7r3_fw_v310/dumps/s1/profile.check"', "pull", 40)
print("pull:", line)
if os.path.exists(os.path.join(svc_auto.WORK, "profile.check")):
    data = open(os.path.join(svc_auto.WORK, "profile.check"), "rb").read()
    print("bytes", len(data), data[:60])
