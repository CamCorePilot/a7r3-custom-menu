import hashlib
import os
import sys

sys.path.insert(0, r'tools')
import a7r_run as r

art = os.path.join(r'dumps', 'deploy', 'artifacts', 'libIMDB.candidate.so')
print('local sha1', hashlib.sha1(open(art, 'rb').read()).hexdigest(), os.path.getsize(art))
for c in ('sh! sync',
          'sh! echo 1 > /sys/power/image_drop; cat /sys/power/image_drop',
          'sh! dmesg | busybox tail -2'):
    try:
        r.sh(c, timeout=20)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
try:
    r.sh('sh! sync; reboot', timeout=8)
except Exception as e:  # noqa: BLE001
    print('reboot sent: %s' % type(e).__name__)
