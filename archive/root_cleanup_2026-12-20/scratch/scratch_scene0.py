import os
import re
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

ELF = os.path.join(ROOT, 'build', 'uicheck', 'scene-current.elf')


def sh(cmd, timeout=40):
    line = svc_auto.send(cmd, 'sh!', timeout)
    print('$', cmd)
    print(line)
    return line


svc_auto.send('sh! mount -t tmpfs -o size=16m,mode=0755 tmpfs /tmp_bt', 'sh!', 30)
print(svc_auto.send('push "%s" /tmp_bt/sc.elf' % ELF.replace('\\', '/'), 'push', 90))
sh('sh! chmod 0555 /tmp_bt/sc.elf; ls -l /tmp_bt/sc.elf')
pid_line = svc_auto.send('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline', 'sh!', 25)
print(pid_line)
m = re.search(r'/proc/(\d+)/cmdline', pid_line or '')
if not m:
    raise SystemExit('no im.elf pid')
pid = m.group(1)
print('pid', pid)
print(svc_auto.send('sh! cat /proc/%s/stat' % pid, 'sh!', 25))
print(svc_auto.send('sh! cat /proc/sys/kernel/random/boot_id', 'sh!', 25))
