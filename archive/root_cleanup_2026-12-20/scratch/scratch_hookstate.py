import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto


def bc(op, nonce):
    payload = (b'A7M16S01' + struct.pack('<II', op, 0) + nonce).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 60)
    time.sleep(1.0)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', txt)
    return bytes.fromhex(m.group(2)) if m else None


d = bc(2, b'\x5a' * 16)
if not d:
    print('no reply')
    raise SystemExit(1)
r = d[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
G = 484
print('gfx: version=%d stage=%d status=%d uncertain=%d' % (u(G), u(G + 4), u(G + 8), u(G + 16)))
print('hook: installed(reads)=%d cell(label)=%#x prev(screen)=%#x events(bytes)=%d taps(dirty)=%d'
      % (u(G + 88), u(G + 56), u(G + 52), u(G + 92), u(G + 76)))
