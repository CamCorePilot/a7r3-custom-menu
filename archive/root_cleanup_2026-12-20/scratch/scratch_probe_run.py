import os
import re
import struct
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402


def q(op, extra=b''):
    payload = (b'A7M16S01' + struct.pack('<II', op, 0) + b'\x5a' * 16 + extra).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 40)
    time.sleep(0.8)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', txt)
    if not m:
        return None, txt[-200:]
    return bytes.fromhex(m.group(2)), ''


def show(tag, d):
    r = d[64:64 + 1148]
    u = lambda o: struct.unpack_from('<I', r, o)[0]
    print('%-10s status=%d phase=%d error=%d factory_calls=%d rejected=%d view_live=%d '
          'page.opens=%d page.active=%d stock=%s' %
          (tag, struct.unpack_from('<I', d, 16)[0], u(8), u(12), u(48), u(52), u(68),
           u(196), u(204), [u(660), u(664), u(668)]))


d, err = q(2)
if not d:
    print('query failed', err)
    raise SystemExit(1)
show('before', d)
d, err = q(6)          # arm the probe (diagnostic op 2)
print('arm reply', None if not d else struct.unpack_from('<I', d, 16)[0])
time.sleep(2)
for i in range(4):
    d, err = q(2)
    if d:
        show('after%d' % i, d)
    time.sleep(1.5)
