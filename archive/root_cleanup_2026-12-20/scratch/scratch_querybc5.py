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
svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 40)
time.sleep(0.5)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    text = f.read().decode('utf-8', 'replace')
m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', text)
data = bytes.fromhex(m.group(2))
r = data[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
names = ('version bytes phase error pid owner reference callbacks queued registry_added registry_removed '
         'registry_node factory_calls factory_rejected factory_lr object vptr view_live records_allocated '
         'records_freed backend_guard callback_identity stop_requested backend_kind').split()
print(' '.join('%s=%d' % (n, u(i * 4)) for i, n in enumerate(names)))
# page report offset is printed by layout probe; search for a plausible opens/exits pattern
for off in range(96, 1148 - 12, 4):
    vals = [struct.unpack_from('<I', r, off + 4 * k)[0] for k in range(3)]
    if vals[0] == 1 and vals[1] != 0 and vals[2] != 0 and all(v < 100000 for v in vals):
        print('candidate page report at %d: %s' % (off, vals))
