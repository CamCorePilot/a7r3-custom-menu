import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto


def sh(cmd, wait=30):
    return svc_auto.send(cmd, 'sh!', wait)


line = sh('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline')
print('im pid line:', line)
m = re.search(r'/proc/(\d+)/cmdline', line or '')
if not m:
    print('no im pid')
    raise SystemExit(1)
pid = int(m.group(1))
payload = (b'A7SFQ014' + struct.pack('<II', 1, pid) + bytes(48)).hex()
pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd BF10 %s' % payload, 'pcmd', 60)
time.sleep(1.0)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
mm = re.search(r'OK pcmd BF10 (\d+) ([0-9a-f]+)', txt)
if not mm:
    print('no BF10 reply:', txt[-200:])
    raise SystemExit(1)
data = bytes.fromhex(mm.group(2))
print('reply bytes', len(data), 'status', struct.unpack_from('<I', data, 16)[0] if len(data) > 20 else '?')
