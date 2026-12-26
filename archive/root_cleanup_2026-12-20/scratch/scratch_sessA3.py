import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! echo A; echo B; echo C',
    'sh! ls -l /usr/lib/libIMDB.so /usr/lib/liba7r*.so',
    'sh! ls -la /tmp',
    'sh! cat /proc/mounts',
    'sh! busybox',
]
for c in CMDS:
    try:
        r.sh(c)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
