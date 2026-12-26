import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! dd if=/dev/nflasha15 bs=1024 skip=204289 count=1 2>/dev/null | busybox grep -c libIMDB',
    'sh! dd if=/dev/nflasha15 bs=1024 skip=204289 count=1 2>/dev/null | busybox grep -c a7r_m1',
    'sh! for b in 3601 8710 8712 63331; do dd if=/dev/nflasha15 bs=1024 skip=$b count=1 2>/dev/null | busybox grep -c libIMDB; done',
    'sh! ls -l /usr/lib/libIMDB.so; busybox sha1sum /usr/lib/libIMDB.so',
]
for c in CMDS:
    try:
        r.sh(c)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
