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
print('trace(reads@96)=%d  events(bytes@100)=%d  taps(dirty@76)=%d' % (u(G + 96), u(G + 100), u(G + 76)))
print('cell(label@56)=%#x  prev(screen@52)=%#x  pvm(font_id@60)=%#x' % (u(G + 56), u(G + 52), u(G + 60)))
print('vm(before_layers@80)=%#x  vs(before_screens@84)=%#x  ws(after_layers@88)=%#x  cur(after_screens@92)=%#x'
      % (u(G + 80), u(G + 84), u(G + 88), u(G + 92)))
