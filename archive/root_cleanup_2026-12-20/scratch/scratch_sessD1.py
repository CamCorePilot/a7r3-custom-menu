import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! cat /proc/sys/kernel/random/boot_id',
    'sh! ls -li /usr/lib/libIMDB.so',
    'sh! ls -l /usr/lib/libIMDB.so /usr/lib/libIMDB.a7r*.so',
    'sh! busybox sort /tmp/guard_trace | busybox uniq -c',
    'sh! ls -l /tmp/ready.bin /tmp/a7r3-startup-full-v14',
    'sh! cat /proc/uptime',
]
for c in CMDS:
    try:
        r.sh(c)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
