"""Read the menu module's touch/input diagnostics (BC10 op=2). Run AFTER testing the page, with the camera on USB.

  python tools/svc/read_hook_diag.py
Starts the service-mode daemon if needed (plugging USB while the page is open stops the module, but its report stays readable).
"""
import os
import re
import struct
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import svc_auto  # noqa: E402


def bc(op):
    payload = (b'A7M16S01' + struct.pack('<II', op, 0) + b'\x5a' * 16).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 60)
    time.sleep(1.0)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', txt)
    return bytes.fromhex(m.group(2)) if m else None


if not (svc_auto.in_service_mode() and os.path.exists(svc_auto.LOCK)):
    svc_auto.restore_driver()
    print('daemon', svc_auto.start_daemon())
    time.sleep(2)
d = bc(2)
if not d:
    sys.exit('no reply from the menu module (is libproBC installed and the camera in service mode?)')
r = d[64:64 + 1148]
u = lambda o: struct.unpack_from('<I', r, o)[0]
G = 484  # a7_gfx_report inside the 1148-byte report
print('module phase=%d error=%d view_live=%d factory_calls=%d' % (u(8), u(12), u(68), u(48)))
print('page opens=%d active=%d draws=%d' % (u(184 + 12), u(184 + 20), u(184 + 40)))
print('hook calls            =', u(G + 100))
print('touch frames (0x11013008) =', u(G + 96))
print('taps processed (release)   =', u(G + 76))
print('last touch x,y,state       = %d, %d, %#x' % (struct.unpack_from('<i', r, G + 80)[0], struct.unpack_from('<i', r, G + 84)[0], u(G + 88)))
print('redraws done / refused     = %d / %d' % (u(G + 92), u(G + 56)))
print('last NON-touch event id    = %#x   (0 = none seen; keys visible here would show up)' % u(G + 60))
print('hook thread vs owner thread = %d vs %d   thread_errors=%d' % (u(G + 28), u(G + 20), u(G + 32)))
print('gfx status=%d exception=%d uncertain=%d constructed=%d active=%d' % (u(G + 8), u(G + 12), u(G + 16), u(G + 64), u(G + 68)))
