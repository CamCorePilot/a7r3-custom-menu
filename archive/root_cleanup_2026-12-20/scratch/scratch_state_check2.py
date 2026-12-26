import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

for f in ('liba7r_startup_full_v14.so', 'liba7r_startup_full_v14.so.orig',
          'a7r_touch_boot_v1.bin', 'liba7r_touch_full_runtime_v7.so'):
    line = svc_auto.send('sh! ls -l /usr/lib/%s' % f, 'sh!', 25)
    print(f, '->', line)
