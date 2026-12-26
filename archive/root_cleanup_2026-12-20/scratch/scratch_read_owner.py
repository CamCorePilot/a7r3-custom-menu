import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto


def q(op, nonce):
    payload = (b'A7M16S01' + struct.pack('<II', op, 0) + nonce).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 40)
    time.sleep(1.0)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', txt)
    return bytes.fromhex(m.group(2)) if m else None


d = q(2, b'\x5a' * 16)
if not d:
    print('no query reply')
    raise SystemExit(1)
nonce = d[64 + 1132:64 + 1148]
q(5, nonce)
time.sleep(2)
d = q(2, nonce)
r = d[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
md = 672
print('owner dlopen=%d report_fn=%#x report_rc=%d' % (u(md + 20), u(md + 24), u(md + 28)))
print('owner phase=%d error=%d ready=%d' % (u(md + 32), u(md + 36), u(md + 40)))
print('tl.stage=%d tl.attempted=%d ui_tid=%d entered=%d entry_result=%#x' % (
    u(md + 44), u(md + 48), u(md + 52), u(md + 56), u(md + 60)))
print('tl.attempts=%d verify_calls=%d activation=%d known_core=%d' % (
    u(md + 64), u(md + 68), u(md + 72), u(md + 76)))
