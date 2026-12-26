import os
import re
import subprocess
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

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
print('uptime', svc_auto.send('sh! cat /proc/uptime', 'sh!', 20))
print('im pid', svc_auto.send('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline', 'sh!', 25))
print('libIMDB', svc_auto.send('sh! ls -l /usr/lib/libIMDB.so', 'sh!', 25))
print('module', svc_auto.send('sh! ls -l /usr/lib/liba7r_menu_product_v21.so', 'sh!', 25))
print('profile', svc_auto.send('sh! ls -l /etc/profile /usr/lib/liba7r_startup_full_v14.so.orig', 'sh!', 25))
print('a7r maps', svc_auto.send('sh! busybox grep -c a7r_ /proc/151/maps', 'sh!', 25))
