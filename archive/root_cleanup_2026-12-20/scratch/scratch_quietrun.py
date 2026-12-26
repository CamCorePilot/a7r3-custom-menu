import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import senser_session as S
import svc_auto

# 1) cold reboot for a clean loader state, then leave the camera alone
try:
    svc_auto.send('sh! echo 1 > /sys/power/image_drop; sync; reboot', 'sh!', 8)
except Exception as e:
    print('reboot sent', type(e).__name__)
time.sleep(45)
for i in range(10):
    if S.present_instances(S.VID_MSC, S.PID_MSC):
        print('msc back t+%ds' % (i * 5))
        break
    time.sleep(5)

# 2) quiet window: no commands at all, camera idles in normal mode
print('quiet 300s ...')
time.sleep(300)

# 3) reattach and read the loader verdict
for p in os.popen('powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \\"Name=\'python.exe\'\\" | Where-Object { $_.CommandLine -like \'*svc_daemon.py*\' } | Select-Object -ExpandProperty ProcessId"').read().split():
    try:
        os.kill(int(p), 9)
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
line = svc_auto.send('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline', 'sh!', 30)
pid = int(re.search(r'/proc/(\d+)/cmdline', line).group(1))
print('im pid', pid)
print('touch maps', svc_auto.send('sh! busybox grep -c a7r_touch /proc/%d/maps' % pid, 'sh!', 25))
