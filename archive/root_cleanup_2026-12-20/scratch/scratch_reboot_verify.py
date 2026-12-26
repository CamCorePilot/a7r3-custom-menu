import os
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

NAME = 'liba7r_menu_product_v21.so'
WANT = '91cdab95948aab35'


def sh(cmd, timeout=40):
    line = svc_auto.send(cmd, 'sh!', timeout)
    print('$', cmd, '=>', line)
    return line or ''


if not (svc_auto.in_service_mode() and os.path.exists(os.path.join(svc_auto.WORK, 'daemon.lock'))):
    svc_auto.restore_driver()
    print('daemon', svc_auto.start_daemon())
    time.sleep(2)
    print(svc_auto.send('term on', 'term', 20))

out = sh('sh! busybox sha1sum /usr/lib/%s; ls -l /usr/lib/%s' % (NAME, NAME))
if WANT not in out:
    print('file is not the new build; aborting')
    raise SystemExit(1)
sh('sh! sync')
time.sleep(4)
sh('sh! sync; echo 1 > /sys/power/image_drop; dmesg | busybox tail -1')
time.sleep(1)
try:
    svc_auto.send('sh! sync; reboot', 'sh!', 8)
except Exception as e:  # noqa: BLE001
    print('reboot sent', type(e).__name__)
