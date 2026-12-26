import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

for p in os.popen('powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \\"Name=\'python.exe\'\\" | Where-Object { $_.CommandLine -like \'*svc_daemon.py*\' } | Select-Object -ExpandProperty ProcessId"').read().split():
    try:
        os.kill(int(p), 9)
    except Exception:
        pass
time.sleep(2)
try:
    os.remove(svc_auto.LOCK)
except OSError:
    pass
svc_auto.restore_driver()
print('daemon', svc_auto.start_daemon())
time.sleep(1)
print('term', svc_auto.send('term on', 'term', 30))
print('uptime', svc_auto.send('sh! cat /proc/uptime', 'sh!', 20))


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
    print('proBC no reply')
    raise SystemExit(1)
r = d[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
print('resident: phase=%d error=%d' % (u(8), u(12)))
nonce = d[64 + 1132:64 + 1148]
bc(6, nonce)
time.sleep(2)
d = bc(2, nonce)
r = d[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
G = 484
print('page: opens=%d active=%d error=%d draws=%d' % (u(196), u(204), u(232), u(224)))
print('v7: rc=%d label_live=%d fonts0=%#x fonts1=%#x status=%d' % (
    u(G + 0), u(G + 4), u(G + 8), u(G + 12), u(G + 36)))
print('v7: widget=%#x layer=%#x label0=%#x footer=%#x' % (u(G + 24), u(G + 40), u(G + 56), u(G + 52)))
print('hook: calls=%d taps=%d cell=%#x prev=%#x' % (u(G + 100), u(G + 76), u(G + 52), u(G + 52)))
