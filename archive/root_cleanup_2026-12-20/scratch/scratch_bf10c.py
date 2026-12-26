import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

line = svc_auto.send('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline', 'sh!', 30)
m = re.search(r'/proc/(\d+)/cmdline', line or '')
pid = int(m.group(1))
payload = (b'A7SFQ014' + struct.pack('<II', 1, pid) + bytes(48)).hex()
pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd BF10 %s' % payload, 'pcmd', 90)
time.sleep(1.5)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
mm = re.search(r'OK pcmd BF10 (\d+) ([0-9a-f]+)', txt)
data = bytes.fromhex(mm.group(2))
w = lambda i: struct.unpack_from('<I', data, i * 4)[0]
print('tl words 1952..1978:', [w(1952 + i) for i in range(27)])
print('owner build=0x%08x phase=%d' % (w(2), w(3)))
print('ctx: bootstrap accepted=%d inflight=%d error=%d mailbox=%d ingress_error=%d' % (w(315), w(316), w(317), w(318), w(319)))
print('ready_status', [w(304), w(305), w(306), w(307)])
