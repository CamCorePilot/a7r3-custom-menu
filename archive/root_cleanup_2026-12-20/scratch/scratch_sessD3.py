import sys

sys.path.insert(0, r'tools')
import a7r_run as r

for c in ('sh! cat /sys/power/image_mode', 'sh! ls -li /usr/lib/libIMDB.so',
          'sh! busybox sha1sum /usr/lib/liba7r_startup_full_v14.so /tmp_bt/cand 2>/dev/null',
          'sh! echo 0 > /sys/power/image_mode; cat /sys/power/image_mode; sync'):
    try:
        r.sh(c, timeout=20)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
try:
    r.sh('sh! sync; reboot', timeout=8)
except Exception as e:  # noqa: BLE001
    print('reboot sent: %s' % type(e).__name__)
