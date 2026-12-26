import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print(svc_auto.send('sh! ls -l /usr/lib/liba7r_startup_full_v14.so /usr/lib/liba7r_startup_full_v14.so.orig /usr/lib/a7r_touch_boot_v1.bin /usr/lib/liba7r_touch_full_runtime_v7.so', 'sh!', 30))
print(svc_auto.send('sh! ls /tmp_bt', 'sh!', 25))
