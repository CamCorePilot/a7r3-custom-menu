import os
import sys

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto

WORK = svc_auto.WORK
BOOT = '89b16349-95b4-468f-9c7b-69e760c648d7'
files = [('/tmp/a7r3-startup-full-v14/failure-%s.bin' % BOOT, 'failure.bin'),
         ('/tmp/a7r3-startup-full-v14/report-%s.bin' % BOOT, 'report.bin')]
for remote, name in files:
    local = os.path.join(WORK, name)
    if os.path.exists(local):
        os.remove(local)
    svc_auto.send('pull %s "%s"' % (remote, local.replace("\\", "/")), "pull", 60)
    print(name, os.path.getsize(local) if os.path.exists(local) else 'MISSING')
