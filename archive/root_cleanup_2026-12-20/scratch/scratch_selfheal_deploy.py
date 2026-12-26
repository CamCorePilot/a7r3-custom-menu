import hashlib
import os
import re
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

GOOD = os.path.abspath(r'build\ui-v7b\liba7r_menu_product_v21.so').replace('\\', '/')
PROFILE = os.path.abspath(r'dumps\deploy\profile_selfheal').replace('\\', '/')
print('good module', hashlib.sha256(open(GOOD, 'rb').read()).hexdigest()[:16], os.path.getsize(GOOD))


def sh(cmd, wait=30):
    print('   ', svc_auto.send(cmd, 'sh!', wait))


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
sh('term on')
sh('sh! mount -o remount,rw /usr')
sh('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
svc_auto.send('push "%s" /tmp_bt/module.so' % GOOD, 'push', 120)
svc_auto.send('push "%s" /tmp_bt/profile' % PROFILE, 'push', 60)
sh('sh! cp /tmp_bt/module.so /usr/lib/liba7r_menu_product_v21.so.good; chmod 0555 /usr/lib/liba7r_menu_product_v21.so.good')
sh('sh! cp /etc/profile /etc/profile.bak_a7r 2>/dev/null; cp /tmp_bt/profile /etc/profile; chmod 0644 /etc/profile')
sh('sh! sync')
sh('sh! ls -l /usr/lib/liba7r_menu_product_v21.so.good /etc/profile /etc/profile.bak_a7r')
sh('sh! busybox head -2 /etc/profile')
