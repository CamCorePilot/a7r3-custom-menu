import os
import re
import struct
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

payload = (b'A7M16S01' + struct.pack('<II', 2, 0) + b'\x5a' * 16).hex()
pos = os.path.getsize(svc_auto.LOG)
print(svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 40))
time.sleep(0.5)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    text = f.read().decode('utf-8', 'replace')
m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', text)
if not m:
    print('no reply:', text[-400:])
    raise SystemExit(1)
data = bytes.fromhex(m.group(2))
print('reply bytes', int(m.group(1)), 'magic', data[:8], 'total', len(data))
status, = struct.unpack_from('<I', data, 16)
present, = struct.unpack_from('<I', data, 40)
print('status', status, 'present', present)
r = data[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
print('menu version %d bytes %d phase %d error %d pid %d owner %d' % (u(0), u(4), u(8), u(12), u(16), u(20)))
print('reference %d callbacks %d queued %d registry_added %d removed %d node %d' % (u(24), u(28), u(32), u(36), u(40), u(44)))
print('factory_calls %d rejected %d lr %d object %d vptr %d view_live %d records_alloc %d freed %d' %
      (u(48), u(52), u(56), u(60), u(64), u(68), u(72), u(76)))
print('raw first 24 words', [u(k * 4) for k in range(24)])
