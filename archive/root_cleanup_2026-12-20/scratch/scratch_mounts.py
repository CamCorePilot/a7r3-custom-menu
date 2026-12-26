import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print(svc_auto.send('sh! cat /proc/mounts', 'sh!', 30))
print(svc_auto.send('sh! ls /tmp 2>&1 | busybox head -12', 'sh!', 25))
