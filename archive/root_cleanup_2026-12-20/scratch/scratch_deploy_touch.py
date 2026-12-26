import os
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

CORE = os.path.abspath(r'build\touch\liba7r_touch_full_runtime_v7.so').replace('\\', '/')
MANIFEST = os.path.abspath(r'build\touch\a7r_touch_boot_v1.bin').replace('\\', '/')
SIDECAR = os.path.abspath(r'build\touch\libproF9.so').replace('\\', '/')


def step(cmd, verb='sh!', wait=40):
    line = svc_auto.send(cmd, verb, wait)
    print('   ', line)
    return line


step('sh! mount -o remount,rw /usr')
step('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
step('push "%s" /tmp_bt/touch.so' % CORE, 'push', 90)
step('push "%s" /tmp_bt/manifest.bin' % MANIFEST, 'push', 60)
step('push "%s" /tmp_bt/libproF9.so' % SIDECAR, 'push', 90)
step('sh! ls -l /tmp_bt', 'sh!', 30)
step('sh! cp /tmp_bt/touch.so /usr/lib/liba7r_touch_full_runtime_v7.so; chmod 0555 /usr/lib/liba7r_touch_full_runtime_v7.so', 'sh!', 60)
step('sh! cp /tmp_bt/manifest.bin /usr/lib/a7r_touch_boot_v1.bin; chmod 0444 /usr/lib/a7r_touch_boot_v1.bin', 'sh!', 60)
step('sh! cp /tmp_bt/libproF9.so /usr/lib/libproF9.so; chmod 0555 /usr/lib/libproF9.so', 'sh!', 60)
step('sh! sync', 'sh!', 30)
step('sh! ls -l /usr/lib/liba7r_touch_full_runtime_v7.so /usr/lib/a7r_touch_boot_v1.bin /usr/lib/libproF9.so', 'sh!', 30)
