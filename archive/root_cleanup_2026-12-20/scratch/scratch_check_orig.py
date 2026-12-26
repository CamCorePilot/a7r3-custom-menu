import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print(svc_auto.send('sh! ls -l /usr/lib/liba7r_startup_full_v14.so.orig', 'sh!', 30))
print(svc_auto.send('sh! busybox grep -c a7r_startup /proc/151/maps', 'sh!', 25))
