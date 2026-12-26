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
    print('no reply')
    raise SystemExit(1)
r = d[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
print('phase=%d err=%d patches=%d calls=%d rej=%d live=%d opens=%d' % (
    u(8), u(12), u(228), u(48), u(52), u(68), u(196)))
nonce = d[64 + 1132:64 + 1148]
d2 = bc(5, nonce)     # read-only node ownership check -> page.draws
time.sleep(2)
d3 = bc(2, nonce)
r3 = d3[64:64 + 1148]
u3 = lambda o: struct.unpack_from('<I', r3, o)[0]
print('menu node ours(draws==1)=%d selected_count=%d regcount=%d' % (u3(224), u3(200), u3(220)))
