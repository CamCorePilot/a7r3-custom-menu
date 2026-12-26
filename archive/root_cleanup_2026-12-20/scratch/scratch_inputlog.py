import os
import re
import struct
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

OUT = os.path.join(ROOT, 'dumps', 's1', 'inputlog.txt')
DUMMY = b'\x5a' * 16


def q(op, nonce):
    payload = (b'A7M16S01' + struct.pack('<II', op, 0) + nonce).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 40)
    time.sleep(0.35)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', txt)
    return bytes.fromhex(m.group(2)) if m else None


d = q(2, DUMMY)
if not d:
    print('no initial reply')
    raise SystemExit(1)
nonce = d[64 + 1132:64 + 1148]

seen = []
with open(OUT, 'a', encoding='utf-8') as log:
    log.write('--- session %s ---\n' % time.strftime('%H:%M:%S'))
    end = time.time() + 80
    while time.time() < end:
        d = q(2, nonce)
        if not d:
            continue
        r = d[64:64 + 1148]
        u = lambda o: struct.unpack_from('<I', r, o)[0]
        offered = u(604)          # view.action = last id offered to pass_input (+1)
        main = u(600)
        ev = u(216)
        if offered not in seen:
            seen.append(offered)
            log.write('offered=%#010x main=%d event_count=%d\n' % (offered, main, ev))
            log.flush()
        time.sleep(0.25)
print('captured', [hex(x) for x in seen])
