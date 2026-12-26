import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! busybox sort /tmp/guard_trace | busybox uniq -c',
    'sh! busybox sed -n l /tmp/guard_trace',
    'sh! dd if=/dev/nflasha15 bs=1024 skip=204289 count=1 2>/dev/null | busybox md5sum',
    'sh! dd if=/dev/nflasha15 bs=1024 skip=196611 count=1 2>/dev/null | busybox md5sum',
    'sh! dd if=/dev/nflasha15 bs=1024 skip=204289 count=1 2>/dev/null | busybox sed -n l',
]
for c in CMDS:
    try:
        r.sh(c)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
