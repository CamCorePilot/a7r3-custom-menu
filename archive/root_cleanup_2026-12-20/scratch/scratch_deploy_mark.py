import hashlib
import os
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

MOD = os.path.abspath(r'build\ui-mark\liba7r_menu_product_v21.so').replace('\\', '/')
PROFILE = os.path.abspath(r'dumps\deploy\profile_selfheal').replace('\\', '/')
print('module', hashlib.sha256(open(MOD, 'rb').read()).hexdigest()[:16], os.path.getsize(MOD))


def sh(cmd, wait=30):
    print('   ', svc_auto.send(cmd, 'sh!', wait))


sh('sh! ls -l /usr/lib/liba7r_menu_product_v21.so.good /usr/lib/liba7r_startup_full_v14.so.orig')
sh('sh! mount -o remount,rw /usr')
sh('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
svc_auto.send('push "%s" /tmp_bt/module.so' % MOD, 'push', 120)
svc_auto.send('push "%s" /tmp_bt/profile' % PROFILE, 'push', 60)
sh('sh! cp /tmp_bt/module.so /usr/lib/liba7r_menu_product_v21.so.new; chmod 0555 /usr/lib/liba7r_menu_product_v21.so.new; sync')
sh('sh! mv /usr/lib/liba7r_menu_product_v21.so.new /usr/lib/liba7r_menu_product_v21.so; sync')
sh('sh! cp /tmp_bt/profile /etc/profile; chmod 0644 /etc/profile')
sh('sh! touch /tmp/a7r_menu_ok')
sh('sh! sync')
sh('sh! ls -l /usr/lib/liba7r_menu_product_v21.so /etc/profile /tmp/a7r_menu_ok')
print('cold boot')
try:
    svc_auto.send('sh! echo 1 > /sys/power/image_drop; sync; reboot', 'sh!', 8)
except Exception as e:
    print('   sent', type(e).__name__)
