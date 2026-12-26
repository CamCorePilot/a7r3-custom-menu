"""Drop the stale image FIRST, then write the file, let the write-back commit, then reboot."""
import hashlib
import os
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

NAME = 'liba7r_menu_product_v21.so'
LOCAL = os.path.join(ROOT, 'build', 'uiaa', NAME)
WANT = hashlib.sha1(open(LOCAL, 'rb').read()).hexdigest()
print('local sha1', WANT)


def sh(cmd, timeout=45):
    line = svc_auto.send(cmd, 'sh!', timeout)
    print('$', cmd, '=>', line)
    return line or ''


if not (svc_auto.in_service_mode() and os.path.exists(os.path.join(svc_auto.WORK, 'daemon.lock'))):
    svc_auto.restore_driver()
    print('daemon', svc_auto.start_daemon())
    time.sleep(2)
    print(svc_auto.send('term on', 'term', 20))

sh('sh! echo 1 > /sys/power/image_drop; dmesg | busybox tail -1')
sh('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
sh('sh! mount -o remount,rw /usr')
print(svc_auto.send('push "%s" /tmp_bt/menunew' % LOCAL.replace('\\', '/'), 'push', 90))
sh('sh! cp /tmp_bt/menunew /usr/lib/%s; chmod 0555 /usr/lib/%s' % (NAME, NAME))
sh('sh! sync')
time.sleep(3)
for i in range(3):
    out = sh('sh! busybox sha1sum /usr/lib/%s' % NAME)
    if WANT in out:
        print('vfs sha1 match (attempt %d)' % i)
    time.sleep(4)
    sh('sh! sync')
print('final size', sh('sh! ls -l /usr/lib/%s' % NAME))
try:
    svc_auto.send('sh! sync; reboot', 'sh!', 8)
except Exception as e:  # noqa: BLE001
    print('reboot sent', type(e).__name__)
