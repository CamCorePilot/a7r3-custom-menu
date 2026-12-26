import os
import sys

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

WORK = svc_auto.WORK
CMDS = [
    'sh! ls -l /tmp/a7r3-startup-full-v14 /tmp/a7r-a7b3c5d9e1f2040618283a4c5e6f7081-entry.bin',
    'sh! busybox grep -l liba7r /proc/[0-9]*/maps',
    'sh! busybox grep -c libIMDB /proc/[0-9]*/maps',
    'sh! busybox grep -o "liba7r[a-z_0-9.]*" /proc/[0-9]*/maps | busybox sort | busybox uniq -c',
]
for c in CMDS:
    try:
        r.sh(c, timeout=30)
    except Exception as e:  # noqa: BLE001
        print('!! %s: %s' % (type(e).__name__, e))

for remote, name in (('/tmp/a7r-a7b3c5d9e1f2040618283a4c5e6f7081-entry.bin', 'entry.bin'),):
    local = os.path.join(WORK, name)
    if os.path.exists(local):
        os.remove(local)
    svc_auto.send('pull %s "%s"' % (remote, local.replace("\\", "/")), "pull", 60)
    print(name, os.path.getsize(local) if os.path.exists(local) else 'MISSING')
