import sys
sys.path.insert(0, r'tools')
import a7r_run as r

CMDS = [
    'sh! cat /proc/uptime; cat /proc/sys/kernel/random/boot_id',
    'sh! dmesg | busybox grep -c "PM: resume"',
    'sh! ls -li /usr/lib/libIMDB.so',
    'sh! ls -l /tmp/ready.bin /tmp/bootlog /tmp/loader_probe 2>&1',
    'sh! cat /tmp/bootlog',
    'sh! ls /tmp',
    'sh! dmesg | busybox grep -iE "a7r|ready|IMDB|module" | busybox tail -20',
]
for c in CMDS:
    try:
        r.sh(c, timeout=25)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))
