import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto


def step(cmd, wait=40):
    print('   ', svc_auto.send(cmd, 'sh!', wait))


step('sh! ls -l /usr/lib/liba7r_touch_full_runtime_v7.so /usr/lib/a7r_touch_boot_v1.bin /usr/lib/libproF9.so', 30)
step('sh! sync', 20)
print('cold boot:')
try:
    svc_auto.send('sh! echo 1 > /sys/power/image_drop; sync; reboot', 'sh!', 8)
except Exception as e:
    print('   reboot sent', type(e).__name__)
time.sleep(40)
for i in range(10):
    d = svc_auto.senser_session.present_instances(svc_auto.senser_session.VID_MSC, svc_auto.senser_session.PID_MSC)
    print('msc at t+%ds: %s' % (i * 5, d))
    if d:
        break
    time.sleep(5)
