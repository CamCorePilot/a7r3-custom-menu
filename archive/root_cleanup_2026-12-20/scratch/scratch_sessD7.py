import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! echo 1 > /sys/power/image_drop; echo rc=$?; cat /sys/power/image_drop',
    'sh! cat /sys/power/reboot_reason /sys/power/reboot_timer',
    'sh! dmesg | busybox tail -3',
]
for c in CMDS:
    try:
        r.sh(c, timeout=20)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
