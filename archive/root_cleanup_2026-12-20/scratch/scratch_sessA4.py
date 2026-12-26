import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    r'sh! sed -n l /tmp/guard_trace',
    'sh! ls -la /tmp/a7r3-startup-full-v14',
    'sh! ls /etc',
    'sh! cat /etc/profile',
    'sh! ls -l /usr/bin/im.elf /usr/bin/bootin.elf',
    'sh! grep -l im.elf /proc/[0-9]*/cmdline',
    'sh! cat /etc/fstab',
]
for c in CMDS:
    try:
        r.sh(c)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
