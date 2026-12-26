import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

for cmd in (
    'sh! busybox grep -c a7r_touch_boot /usr/lib/liba7r_startup_full_v14.so',
    'sh! busybox grep -c liba7r_touch_full_runtime /usr/lib/liba7r_startup_full_v14.so',
    'sh! busybox grep -c a7r_touch_boot /usr/lib/liba7r_touch_full_runtime_v7.so',
    'sh! busybox grep -c A7R_Touch_Autostart /usr/lib/liba7r_touch_full_runtime_v7.so',
):
    print(cmd[4:78])
    print('   ', svc_auto.send(cmd, 'sh!', 30))
