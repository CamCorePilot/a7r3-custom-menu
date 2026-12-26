import re
import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

for cmd in ('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline',
            'sh! busybox grep viewUnified4 /proc/151/maps',
            'sh! ls -li /usr/lib/viewUnified4.so',
            'sh! busybox cat /proc/sys/kernel/random/boot_id'):
    print(repr(svc_auto.send(cmd, 'sh!', 25)))
