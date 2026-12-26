import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

for cmd in (
    'sh! ls -l /tmp | busybox grep -i a7r',
    'sh! cat /tmp/a7r3-startup-full-v14 2>&1 | busybox tail -20',
    'sh! busybox find /tmp -maxdepth 2 -name "*touch*" 2>/dev/null',
):
    print(cmd[4:80])
    print('   ', svc_auto.send(cmd, 'sh!', 30))
