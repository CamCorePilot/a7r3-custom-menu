import os
import re
import struct
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402


def query(op, extra=b''):
    payload = (b'A7M16S01' + struct.pack('<II', op, 0) + b'\x5a' * 16 + extra).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 40)
    time.sleep(0.6)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        text = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', text)
    if not m:
        print('no reply for op', op, text[-300:])
        return None
    return bytes.fromhex(m.group(2))


d = query(2)
r = d[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
print('status', struct.unpack_from('<I', d, 16)[0])
print('--- route@128')
print([u(128 + k * 4) for k in range(14)])
print('--- page@184')
print([u(184 + k * 4) for k in range(19)])
print('--- audio(mat)@236? graphics@484')
print('gfx', [u(484 + k * 4) for k in range(10)])
print('view', [u(588 + k * 4) for k in range(18)])
print('stock@660', [u(660 + k * 4) for k in range(3)])
print('--- diagnostic@672 first 40 words')
print([u(672 + k * 4) for k in range(40)])
