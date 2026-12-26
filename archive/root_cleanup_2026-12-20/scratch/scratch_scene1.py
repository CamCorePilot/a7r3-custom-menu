import os
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

PID, START, BOOT = '151', '106', '2dc77813-c285-4c87-83eb-99172476e173'


def sh(cmd, timeout=60):
    line = svc_auto.send(cmd, 'sh!', timeout)
    print('$', cmd)
    print(line)
    return line


sh('sh! /tmp_bt/sc.elf %s %s %s 2>&1' % (PID, START, BOOT), 90)
sh('sh! ls -l /tmp_bt', 30)
