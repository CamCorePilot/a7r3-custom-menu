import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto


def frame(pid):
    payload = (b'A7SFQ014' + struct.pack('<II', 1, pid) + bytes(48)).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BF10 %s' % payload, 'pcmd', 90)
    time.sleep(1.0)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BF10 (\d+) ([0-9a-f]+)', txt)
    return bytes.fromhex(m.group(2)) if m else None


line = svc_auto.send('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline', 'sh!', 30)
pid = int(re.search(r'/proc/(\d+)/cmdline', line).group(1))
for i in range(6):
    d = frame(pid)
    if not d:
        print('no reply')
        break
    w = lambda n: struct.unpack_from('<I', d, n * 4)[0]
    print('t+%2ds stage=%d attempts=%d entered=%d entry=%#x entry_calls=%d preparing=%d cancel=%d ui_tid=%d known_core=%d'
          % (i * 5, w(1955), w(1962), w(1957), w(1960), w(1963), w(1965), w(1966), w(1956), w(1977)))
    time.sleep(4)
print('maps', svc_auto.send('sh! busybox grep -c a7r_touch /proc/%d/maps' % pid, 'sh!', 25))
print('f9', svc_auto.send('sh! busybox grep -c libproF9 /proc/%d/maps' % pid, 'sh!', 25))
