# -*- coding: utf-8 -*-
import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print(svc_auto.send('sh! sync; grep usr /proc/mounts', 'sh!', 25))
svc_auto.send('quit-leave', 'quit-leave', 20)
import time

time.sleep(3)
svc_auto.wait_left_service(90)
svc_auto.restore_driver()
print('left service mode')
