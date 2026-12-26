import sys
sys.path.insert(0, r'tools')
import a7r_run as r

D = 'sh! dd if=/dev/nflasha15 bs=1024 skip=204289 count=1 2>/dev/null | busybox md5sum'
I = 'sh! dd if=/dev/nflasha15 bs=1024 skip=196611 count=1 2>/dev/null | busybox md5sum'

CMDS = [
    # baseline
    'sh! ls -li /usr/lib/libIMDB.so',
    D, I,
    # A: new file (known to persist)
    'sh! mount -o remount,rw /usr; echo M1 > /usr/lib/a7r_m1.txt; ls -l /usr/lib/a7r_m1.txt',
    'sh! sync; ' + D[4:],
    # B: rename byte-identical copy over libIMDB.so
    'sh! cp /usr/lib/libIMDB.so /usr/lib/libIMDB.a7r-x.so && ls -li /usr/lib/libIMDB.a7r-x.so',
    'sh! sync; ' + D[4:],
    'sh! mv /usr/lib/libIMDB.a7r-x.so /usr/lib/libIMDB.so; ls -li /usr/lib/libIMDB.so',
    'sh! sync; ' + D[4:],
    'sh! sleep 8; ' + D[4:],
    'sh! mount -o remount,ro /usr; grep usr /proc/mounts',
    'sh! sync; ' + D[4:] + '; ' + I[4:],
    'sh! ls -li /usr/lib/libIMDB.so /usr/lib/a7r_m1.txt',
]
for c in CMDS:
    try:
        r.sh(c)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
