import hashlib
import os
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

MOD = os.path.abspath(r'build\ui-start\liba7r_menu_product_v21.so').replace('\\', '/')
print('module', hashlib.sha256(open(MOD, 'rb').read()).hexdigest()[:16], os.path.getsize(MOD))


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
svc_auto.send('push "%s" /tmp_bt/module.so' % MOD, 'push', 120)
sh('sh! cp /tmp_bt/module.so /usr/lib/liba7r_menu_product_v21.so.good; chmod 0555 /usr/lib/liba7r_menu_product_v21.so.good')
sh('sh! cp /tmp_bt/module.so /usr/lib/liba7r_menu_product_v21.so.new; chmod 0555 /usr/lib/liba7r_menu_product_v21.so.new; sync')
sh('sh! mv /usr/lib/liba7r_menu_product_v21.so.new /usr/lib/liba7r_menu_product_v21.so; sync')
sh('sh! ls -l /usr/lib/liba7r_menu_product_v21.so /usr/lib/liba7r_menu_product_v21.so.good')
print('cold boot')
try:
    svc_auto.send('sh! echo 1 > /sys/power/image_drop; sync; reboot', 'sh!', 8)
except Exception as e:
    print('   sent', type(e).__name__)
