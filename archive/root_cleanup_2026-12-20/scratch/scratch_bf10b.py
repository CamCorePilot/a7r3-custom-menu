import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto


def sh(cmd, wait=30):
    return svc_auto.send(cmd, 'sh!', wait)


svc_auto.restore_driver()
print('daemon', svc_auto.start_daemon())
time.sleep(1)
print('term', svc_auto.send('term on', 'term', 30))
line = sh('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline')
print('im pid line:', line)
m = re.search(r'/proc/(\d+)/cmdline', line or '')
if not m:
    print('no im pid')
    raise SystemExit(1)
pid = int(m.group(1))
payload = (b'A7SFQ014' + struct.pack('<II', 1, pid) + bytes(48)).hex()
pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd BF10 %s' % payload, 'pcmd', 90)
time.sleep(1.5)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
mm = re.search(r'OK pcmd BF10 (\d+) ([0-9a-f]+)', txt)
if not mm:
    print('no BF10 reply:', txt[-300:])
    raise SystemExit(1)
data = bytes.fromhex(mm.group(2))
w = lambda i: struct.unpack_from('<I', data, i * 4)[0] if len(data) >= (i + 1) * 4 else 0
print('reply bytes', len(data), 'hdr', [w(i) for i in range(4)])
print('owner phase=%d error=%d ready=%d' % (w(3), w(4), w(8)))
print('tl.stage=%d attempted=%d ui_tid=%d entered=%d entry_result=%#x attempts=%d verify_calls=%d activation=%d known_core=%d' % (
    w(1955), w(1954), w(1956), w(1957), w(1960), w(1962), w(1968), w(1972), w(1977)))
