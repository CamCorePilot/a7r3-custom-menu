import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

for cmd in (
    'sh! busybox grep -c a7r_touch /proc/152/maps',
    'sh! busybox grep a7r_touch /proc/152/maps',
    'sh! busybox grep -c a7r_startup /proc/152/maps',
    'sh! busybox grep -c menu_product /proc/152/maps',
    'sh! ls -l /usr/lib/libproF9.so /usr/lib/a7r_touch_boot_v1.bin',
    'sh! cat /proc/152/cmdline; echo',
):
    line = svc_auto.send(cmd, 'sh!', 30)
    print(cmd[4:70])
    print('   ', line)
