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
    print('no reply')
    raise SystemExit(1)
r = d[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
A = 160
print('runtime: abi=%d phase=%d error=%d' % (u(A), u(A + 4), u(A + 8)))
print('audio:   phase=%d epoch=%d error=%d word=%#x' % (u(A + 160 + 12), u(A + 160 + 16), u(A + 160 + 20), u(A + 160 + 24)))
print('owner:   phase=%d error=%d' % (u(A + 288), u(A + 288 + 4)))
S = A + 780
names = ['phase', 'error', 'word', 'fatal', 'revokes', 'commits', 'rejected', 'desired', 'bind_gen', 'bind_ctl',
         'samples', 'media_reason', 'media_avail', 'f4_calls', 'refreshes', 'qualified', 'usb_queue',
         'usb_callbacks', 'usb_active', 'usb_target', 'usb_error', 'last_reason', 'txn_word', 'rebinding']
print('supervisor:', {n: u(S + i * 4) for i, n in enumerate(names)})
print('policy:  ', [u(A + 636 + i * 4) for i in range(8)])
print('resources:', [u(A + 716 + i * 4) for i in range(10)])
print('capture: ', [u(A + 876 + i * 4) for i in range(8)])
