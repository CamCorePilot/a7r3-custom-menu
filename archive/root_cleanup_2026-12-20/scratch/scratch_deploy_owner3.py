import hashlib
import os
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

OWNER = os.path.abspath(r'build\owner-relax3\liba7r_startup_full_v14.so').replace('\\', '/')
MANIFEST = os.path.abspath(r'build\touch-relax3\a7r_touch_boot_v1.bin').replace('\\', '/')
TOUCH = os.path.abspath(r'build\touch-relax3\liba7r_touch_full_runtime_v7.so').replace('\\', '/')


def sh(cmd, wait=40):
    print('   ', svc_auto.send(cmd, 'sh!', wait))


for p in (OWNER, MANIFEST, TOUCH):
    print('  ', hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16], os.path.basename(p))
print('rollback copies:')
sh('sh! ls -l /usr/lib/liba7r_startup_full_v14.so.orig')
print('enter', svc_auto.start_daemon())
time.sleep(1)
sh('term on')
sh('sh! mount -o remount,rw /usr')
sh('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
svc_auto.send('push "%s" /tmp_bt/owner.so' % OWNER, 'push', 90)
svc_auto.send('push "%s" /tmp_bt/manifest.bin' % MANIFEST, 'push', 60)
svc_auto.send('push "%s" /tmp_bt/touch.so' % TOUCH, 'push', 120)
sh('sh! cp /tmp_bt/owner.so /usr/lib/liba7r_startup_full_v14.so.new; chmod 0555 /usr/lib/liba7r_startup_full_v14.so.new; sync')
sh('sh! mv /usr/lib/liba7r_startup_full_v14.so.new /usr/lib/liba7r_startup_full_v14.so; sync')
sh('sh! cp /tmp_bt/touch.so /usr/lib/liba7r_touch_full_runtime_v7.so; chmod 0555 /usr/lib/liba7r_touch_full_runtime_v7.so')
sh('sh! cp /tmp_bt/manifest.bin /usr/lib/a7r_touch_boot_v1.bin; chmod 0444 /usr/lib/a7r_touch_boot_v1.bin')
sh('sh! sync')
sh('sh! ls -l /usr/lib/liba7r_startup_full_v14.so /usr/lib/a7r_touch_boot_v1.bin /usr/lib/liba7r_touch_full_runtime_v7.so')
print('cold boot')
try:
    svc_auto.send('sh! echo 1 > /sys/power/image_drop; sync; reboot', 'sh!', 8)
except Exception as e:
    print('   sent', type(e).__name__)
