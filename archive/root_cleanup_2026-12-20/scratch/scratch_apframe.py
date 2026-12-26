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

AP = 512  # bundle.ap word offset in the owner frame
print('ap runtime  :', [w(AP + i) for i in range(8)])
print('ap audio    :', [w(AP + 40 + i) for i in range(8)])
print('ap owner    :', [w(AP + 72 + i) for i in range(8)])
S = AP + 195
print('ap supervisor:', [w(S + i) for i in range(24)])
print('ap policy   :', [w(AP + 159 + i) for i in range(8)])
print('ap resources:', [w(AP + 179 + i) for i in range(8)])
print('ap capture  :', [w(AP + 219 + i) for i in range(8)])
