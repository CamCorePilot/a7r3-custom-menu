import hashlib
import os
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

CORE = os.path.abspath(r'build\touch-relax4\liba7r_touch_full_runtime_v7.so').replace('\\', '/')
MANIFEST = os.path.abspath(r'build\touch-relax4\a7r_touch_boot_v1.bin').replace('\\', '/')


def sh(cmd, wait=40):
    print('   ', svc_auto.send(cmd, 'sh!', wait))


print('check rollback copies:')
sh('sh! ls -l /usr/lib/liba7r_startup_full_v14.so.orig')
sh('sh! ls -l /usr/lib/liba7r_startup_full_v14.so')
sh('sh! mount -o remount,rw /usr')
sh('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
svc_auto.send('push "%s" /tmp_bt/touch.so' % CORE, 'push', 120)
svc_auto.send('push "%s" /tmp_bt/manifest.bin' % MANIFEST, 'push', 60)
sh('sh! cp /tmp_bt/touch.so /usr/lib/liba7r_touch_full_runtime_v7.so.new; chmod 0555 /usr/lib/liba7r_touch_full_runtime_v7.so.new; sync')
sh('sh! mv /usr/lib/liba7r_touch_full_runtime_v7.so.new /usr/lib/liba7r_touch_full_runtime_v7.so; sync')
sh('sh! cp /tmp_bt/manifest.bin /usr/lib/a7r_touch_boot_v1.bin.new; chmod 0444 /usr/lib/a7r_touch_boot_v1.bin.new; sync')
sh('sh! mv /usr/lib/a7r_touch_boot_v1.bin.new /usr/lib/a7r_touch_boot_v1.bin; sync')
sh('sh! ls -l /usr/lib/liba7r_touch_full_runtime_v7.so /usr/lib/a7r_touch_boot_v1.bin')
print('cold boot')
try:
    svc_auto.send('sh! echo 1 > /sys/power/image_drop; sync; reboot', 'sh!', 8)
except Exception as e:
    print('   sent', type(e).__name__)
