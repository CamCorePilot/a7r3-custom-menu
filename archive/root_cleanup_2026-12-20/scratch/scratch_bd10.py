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

req = bytearray(320)
req[0:8] = b'A7B210F1'
struct.pack_into('<II', req, 8, 1, 0)
struct.pack_into('<I', req, 16, 2)  # op = AP_QUERY
pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd BD10 %s' % bytes(req).hex(), 'pcmd', 90)
time.sleep(1.5)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
mm = re.search(r'OK pcmd BD10 (\d+) ([0-9a-f]+)', txt)
if not mm:
    print('no BD10 reply:', txt[-220:])
    raise SystemExit(1)
data = bytes.fromhex(mm.group(2))
print('reply', len(data), data[0:8])
w = lambda i: struct.unpack_from('<I', data, i * 4)[0]
print('hdr: abi=%d op=%d rc=%d flags=%d pid=%d tid=%d entry=%#x ap_bytes=%d ap_size=%d'
      % (w(2), w(3), w(4), w(5), w(6), w(7), w(10), w(11), w(12)))
AP = 128
print('runtime: phase=%d stage=%d error=%d thread_created=%d worker_tid=%d stop=%d'
      % (w(AP // 4 + 2), w(AP // 4 + 3), w(AP // 4 + 4), w(AP // 4 + 5), w(AP // 4 + 8), w(AP // 4 + 9)))
F = (AP + 716) // 4
names = ['pinned', 'qualified', 'checks', 'last_detail', 'alloc_att', 'reg_att', 'prepared', 'registered',
         'partial_hold', 'table_checks', 'proc_checks', 'payload_checks', 'stock_checks', 'owned_mode', 'gate', 'local_revoke']
print('resources:', {n: w(F + i) for i, n in enumerate(names)})
S = (AP + 780) // 4
sn = ['phase', 'error', 'word', 'fatal', 'revokes', 'commits', 'rejected', 'desired', 'bind_gen', 'bind_ctl',
      'samples', 'media_reason', 'media_avail', 'f4_calls', 'refreshes', 'qualified']
print('supervisor:', {n: w(S + i) for i, n in enumerate(sn)})
