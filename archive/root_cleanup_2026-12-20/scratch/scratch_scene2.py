import os
import re
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402


def sh(cmd, timeout=60):
    line = svc_auto.send(cmd, 'sh!', timeout)
    print('$', cmd)
    print(line)
    return line or ''


svc_auto.send('sh! mount -t tmpfs -o size=16m,mode=0755 tmpfs /tmp_bt', 'sh!', 30)
print(svc_auto.send('push "%s" /tmp_bt/sc.elf' % os.path.join(ROOT, 'build', 'uicheck', 'scene-current.elf').replace('\\', '/'), 'push', 90))
sh('sh! chmod 0555 /tmp_bt/sc.elf')
line = sh('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline')
m = re.search(r'/proc/(\d+)/cmdline', line)
pid = m.group(1)
stat = sh('sh! cat /proc/%s/stat' % pid)
fields = stat.split(')', 1)[1].split()
start = fields[19]
boot = sh('sh! cat /proc/sys/kernel/random/boot_id').strip().split()[-1]
print('pid', pid, 'start', start, 'boot', boot)
sh('sh! /tmp_bt/sc.elf %s %s %s 2>&1' % (pid, start, boot), 120)
