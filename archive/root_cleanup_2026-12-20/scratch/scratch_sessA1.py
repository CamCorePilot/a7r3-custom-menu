import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! grep -E "usr|tmp" /proc/mounts',
    'sh! ls -l /dev/dnflasha15 /dev/nflasha15',
    'sh! ls -id /usr/lib',
    'sh! ls -li /usr/lib/libIMDB.so /usr/lib/libIMDB.a7r*',
    'sh! cat /proc/sys/kernel/random/boot_id',
    'sh! cat /proc/uptime',
    'sh! ls -l /tmp/profile /tmp/guard_trace /tmp/a7r3-startup-full-v14',
    'sh! cat /tmp/guard_trace',
    'sh! ls -l /usr/bin/a7r-boot-guard-v21.elf',
]
for c in CMDS:
    try:
        r.sh(c)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
