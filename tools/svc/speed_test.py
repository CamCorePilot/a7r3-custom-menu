import os
import sys
import time

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import svc_auto  # noqa: E402

if not (svc_auto.in_service_mode() and os.path.exists(svc_auto.LOCK)):
    svc_auto.stop_session() if svc_auto.in_service_mode() else None
    svc_auto.restore_driver()
    print("session", svc_auto.start_daemon())
    time.sleep(2)
    print(svc_auto.send("term on", "term", 20))
local = os.path.join(svc_auto.WORK, "chunk.part")
total = 0
start = time.time()
for i in range(3):
    t0 = time.time()
    line = svc_auto.send("sh! dd if=/dev/nflasha15 of=/tmp_bt/c.bin bs=65536 count=16 skip=%d" % i, "sh!", 60)
    t1 = time.time()
    if os.path.exists(local):
        os.remove(local)
    line = svc_auto.send('pull /tmp_bt/c.bin "%s"' % local.replace("\\", "/"), "pull", 180)
    t2 = time.time()
    n = os.path.getsize(local) if os.path.exists(local) else 0
    total += n
    print("chunk%d dd=%.2fs pull=%.2fs bytes=%d" % (i, t1 - t0, t2 - t1, n))
print("total %.0f bytes in %.1fs = %.1f KB/s" % (total, time.time() - start, total / 1024.0 / (time.time() - start)))
