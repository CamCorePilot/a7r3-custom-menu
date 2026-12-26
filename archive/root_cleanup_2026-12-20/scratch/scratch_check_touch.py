import re
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

svc_auto.restore_driver()
print('daemon', svc_auto.start_daemon())
time.sleep(1)
print('term', svc_auto.send('term on', 'term', 25))
print('uptime', svc_auto.send('sh! cat /proc/uptime', 'sh!', 20))
print('im pid', svc_auto.send('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline', 'sh!', 25))
print('touch in maps', svc_auto.send('sh! busybox grep -c a7r_touch /proc/151/maps', 'sh!', 25))
print('maps hit line', svc_auto.send('sh! busybox grep a7r_touch /proc/151/maps', 'sh!', 25))
print('owner loaded', svc_auto.send('sh! busybox grep -c a7r_startup /proc/151/maps', 'sh!', 25))
print('libs', svc_auto.send('sh! ls -l /usr/lib/liba7r_touch_full_runtime_v7.so /usr/lib/libproF9.so', 'sh!', 25))
