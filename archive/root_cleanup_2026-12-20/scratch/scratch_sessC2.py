import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! cat /sys/power/image_dev',
    'sh! cat /sys/power/image_mode',
    'sh! echo 0 > /sys/power/image_mode; cat /sys/power/image_mode',
    'sh! ls -li /usr/lib/libIMDB.so; sync',
    # reboot; the terminal will drop, so allow a short timeout and ignore the failure
]
for c in CMDS:
    try:
        r.sh(c, timeout=20)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
try:
    r.sh('sh! sync; reboot', timeout=8)
except Exception as e:  # noqa: BLE001
    print('reboot sent: %s' % type(e).__name__)
