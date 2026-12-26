"""Query the resident v7 menu module through the libproBC sidecar (ProductInfo 0xBC10)."""
import os
import struct
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import senser_session  # noqa: E402

ART = os.path.join(ROOT, 'dumps', 'deploy', 'artifacts')
PROBC = os.path.join(ROOT, 'build', 'uinew', 'libproBC.so')

s = senser_session.Senser.attach()
s.term_on()
time.sleep(0.3)


def sh(cmd, timeout=30):
    out = s.run(cmd, timeout=timeout, force=True)
    print('$ ' + cmd)
    print(out)
    return out


sh('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
print('push', s.push(PROBC, '/tmp_bt/probc.so'))
sh('sh! mount -o remount,rw /usr; cp /tmp_bt/probc.so /usr/lib/libproBC.so; chmod 0555 /usr/lib/libproBC.so; ls -l /usr/lib/libproBC.so')

payload = b'A7M16S01' + struct.pack('<II', 2, 0) + bytes(16)
for attempt in range(3):
    try:
        out = s.cam._sendProductInfoPacket(0, 0xBC10, payload)
        print('reply len', len(out))
        if len(out) >= 64 + 1148:
            magic = out[:8]
            status, = struct.unpack_from('<I', out, 16)
            rep_bytes, = struct.unpack_from('<I', out, 20)
            present, = struct.unpack_from('<I', out, 40)
            r = out[64:64 + 1148]
            u = lambda o: struct.unpack_from('<I', r, o)[0]
            print('magic', magic, 'status', status, 'rep_bytes', rep_bytes, 'present', present)
            print('version', u(0), 'bytes', u(4), 'phase', u(8), 'error', u(12), 'pid', u(16), 'owner', u(20))
            print('registry_added', u(36), 'registry_removed', u(40), 'factory_calls', u(48),
                  'factory_rejected', u(52), 'view_live', u(68), 'records_allocated', u(72))
        break
    except Exception as e:  # noqa: BLE001
        print('attempt', attempt, type(e).__name__, e)
        time.sleep(1.5)
