import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

for cmd in (
    'sh! /usr/bin/openssl dgst -sha256 /usr/lib/liba7r_startup_full_v14.so',
    'sh! busybox od -An -tx1 /usr/lib/a7r_touch_boot_v1.bin',
    'sh! ls -l /usr/lib/a7r_touch_boot_v1.bin /usr/lib/liba7r_startup_full_v14.so',
):
    print(cmd)
    print('   ', svc_auto.send(cmd, cmd.split()[1], 40))
