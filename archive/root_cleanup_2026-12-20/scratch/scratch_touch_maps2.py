import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print(svc_auto.send('sh! cat /proc/uptime', 'sh!', 20))
print(svc_auto.send('sh! busybox grep -c a7r_touch /proc/151/maps', 'sh!', 25))
print(svc_auto.send('sh! busybox grep a7r_touch /proc/151/maps', 'sh!', 25))
print(svc_auto.send('sh! busybox grep -c libproF9 /proc/151/maps', 'sh!', 25))
print(svc_auto.send('sh! ls -l /usr/lib/liba7r_touch_full_runtime_v7.so', 'sh!', 25))
