import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! ls -l /usr/lib/a7r_m1.txt /usr/lib/libIMDB.a7r-x.so 2>&1',
    'sh! dd if=/usr/lib/libIMDB.so bs=1024 count=1 2>/dev/null | busybox sha1sum',
    'sh! dd if=/dev/nflasha15 bs=1024 skip=2958 count=1 2>/dev/null | busybox sha1sum',
    'sh! dd if=/dev/nflasha15 bs=512 skip=408578 count=1 2>/dev/null | busybox sha1sum',
    'sh! ls /sys/power',
    'sh! dmesg | busybox grep -c "PM: resume"',
]
for c in CMDS:
    try:
        r.sh(c, timeout=25)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
