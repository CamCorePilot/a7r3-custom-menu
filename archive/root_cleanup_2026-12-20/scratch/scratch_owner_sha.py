import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print(svc_auto.send('sh! busybox sha256sum /usr/lib/liba7r_startup_full_v14.so', 'sh!', 30))
print(svc_auto.send('sh! ls -l /usr/lib | busybox grep a7r', 'sh!', 30))
print(svc_auto.send('sh! ls /usr/lib/a7r_touch_boot_v1.bin /usr/lib/liba7r_touch_full_runtime_v7.so 2>&1', 'sh!', 30))
