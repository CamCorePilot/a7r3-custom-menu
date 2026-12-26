import os
import re
import struct
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

DUMMY = b'\x5a' * 16


def q(op, nonce):
    payload = (b'A7M16S01' + struct.pack('<II', op, 0) + nonce).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 40)
    time.sleep(0.8)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', txt)
    if not m:
        return None, txt[-160:]
    return bytes.fromhex(m.group(2)), ''


def show(tag, d):
    r = d[64:64 + 1148]
    u = lambda o: struct.unpack_from('<I', r, o)[0]
    print('%-8s status=%d phase=%d err=%d calls=%d rej=%d live=%d opens=%d active=%d stock=%s diag.stage=%d' %
          (tag, struct.unpack_from('<I', d, 16)[0], u(8), u(12), u(48), u(52), u(68),
           u(196), u(204), [u(660), u(664), u(668)], u(672)))


d, err = q(2, DUMMY)
if not d:
    print('query failed', err)
    raise SystemExit(1)
show('before', d)
nonce = d[64 + 1132:64 + 1148]
print('module nonce', nonce.hex())
d2, err = q(6, nonce)
print('arm reply', 'none' if not d2 else struct.unpack_from('<I', d2, 16)[0])
if d2:
    show('arm', d2)
for i in range(5):
    time.sleep(1.5)
    d3, _ = q(2, nonce)
    if d3:
        show('after%d' % i, d3)
