import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! cat /sys/power/image_drop; cat /sys/power/image_mem',
    'sh! ls -li /usr/lib/libIMDB.so',
    'sh! sync; echo 3 > /proc/sys/vm/drop_caches; ls -li /usr/lib/libIMDB.so',
    'sh! ls -li /usr/lib/libIMDB.so',
]
for c in CMDS:
    try:
        r.sh(c, timeout=25)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
