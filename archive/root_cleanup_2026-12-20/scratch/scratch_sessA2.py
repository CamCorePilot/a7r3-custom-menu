import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! echo A; echo B; echo C',
    'sh! ls /usr/lib | head -4',
    'sh! ls -l /usr/lib/libIMDB.so',
    'sh! ls -l /dev/dnflasha15; ls -l /dev/nflasha1*',
    'sh! ls -la /tmp',
    'sh! od -c /tmp/guard_trace',
    'sh! cat /setting/env.txt',
]
for c in CMDS:
    try:
        r.sh(c)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
