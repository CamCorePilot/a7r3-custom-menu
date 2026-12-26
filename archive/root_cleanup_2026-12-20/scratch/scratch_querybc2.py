"""Enter service mode and query the resident v7 menu module via ProductInfo 0xBC10 (one process)."""
import os
import struct
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import senser_session  # noqa: E402

PROBC = os.path.join(ROOT, 'build', 'uinew', 'libproBC.so')
LOG = os.path.join(ROOT, 'dumps', 's2', 'querybc.log')


def log(msg):
    print(msg, flush=True)
    with open(LOG, 'a', encoding='utf-8') as f:
        f.write(str(msg) + '\n')


if senser_session.present_instances(senser_session.VID_SVC, senser_session.PID_SVC):
    s = senser_session.Senser.attach()
else:
    s = senser_session.Senser.from_msc(log=log)
s.term_on()
time.sleep(0.3)


def send(cmd):
    out = s.run(cmd, timeout=35, force=True)
    log('$ ' + cmd)
    log(out)
    return out


send('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
log('push %d' % s.push(PROBC, '/tmp_bt/probc.so'))
send('sh! mount -o remount,rw /usr; cp /tmp_bt/probc.so /usr/lib/libproBC.so; chmod 0555 /usr/lib/libproBC.so; ls -l /usr/lib/libproBC.so')

payload = b'A7M16S01' + struct.pack('<II', 2, 0) + bytes(16)
for attempt in range(3):
    try:
        out = s.cam._sendProductInfoPacket(0, 0xBC10, payload)
        log('reply len %d' % len(out))
        if len(out) >= 64 + 1148:
            status, = struct.unpack_from('<I', out, 16)
            present, = struct.unpack_from('<I', out, 40)
            r = out[64:64 + 1148]
            u = lambda o: struct.unpack_from('<I', r, o)[0]
            log('magic %r status %d present %d' % (out[:8], status, present))
            log('version %d bytes %d phase %d error %d pid %d owner %d' % (u(0), u(4), u(8), u(12), u(16), u(20)))
            log('registry_added %d removed %d factory_calls %d rejected %d view_live %d' %
                (u(36), u(40), u(48), u(52), u(68)))
        break
    except Exception as e:  # noqa: BLE001
        log('attempt %d %s %s' % (attempt, type(e).__name__, e))
        time.sleep(1.5)
log('done')
