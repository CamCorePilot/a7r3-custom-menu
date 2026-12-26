import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print(svc_auto.send('sh! ls -l /tmp/a7r3-startup-full-v14', 'sh!', 25))
print(svc_auto.send('sh! busybox head -c 400 /tmp/a7r3-startup-full-v14/status 2>&1', 'sh!', 25))
print(svc_auto.send('sh! busybox cat /tmp/a7r3-startup-full-v14/*.txt 2>&1', 'sh!', 30))
