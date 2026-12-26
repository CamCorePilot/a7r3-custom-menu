"""Start the service daemon, install libproBC.so and query the v7 menu module (ProductInfo 0xBC10)."""
import os
import re
import struct
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

PROBC = os.path.join(ROOT, 'build', 'uinew', 'libproBC.so')


def tail_log(pos):
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        return f.read().decode('utf-8', 'replace')


def main():
    if not (svc_auto.in_service_mode() and os.path.exists(os.path.join(svc_auto.WORK, 'daemon.lock'))):
        svc_auto.restore_driver()
        ok = svc_auto.start_daemon()
        print('daemon', ok)
        if not ok:
            return 1
        time.sleep(2)
        print('term', svc_auto.send('term on', 'term', 20))
    pos = os.path.getsize(svc_auto.LOG)
    print(svc_auto.send('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt', 'sh!', 30))
    print(svc_auto.send('push "%s" /tmp_bt/probc.so' % PROBC.replace('\\', '/'), 'push', 60))
    print(svc_auto.send('sh! mount -o remount,rw /usr; cp /tmp_bt/probc.so /usr/lib/libproBC.so', 'sh!', 30))
    print(svc_auto.send('sh! chmod 0555 /usr/lib/libproBC.so; ls -l /usr/lib/libproBC.so', 'sh!', 30))

    payload = (b'A7M16S01' + struct.pack('<II', 2, 0) + bytes(16)).hex()
    pos = os.path.getsize(svc_auto.LOG)
    print(svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 40))
    time.sleep(0.5)
    text = tail_log(pos)
    m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', text)
    if not m:
        print('no pcmd reply:', text[-500:])
        return 1
    n = int(m.group(1))
    data = bytes.fromhex(m.group(2))
    print('reply bytes', n, 'magic', data[:8])
    status, = struct.unpack_from('<I', data, 16)
    present, = struct.unpack_from('<I', data, 40)
    print('status', status, 'present', present)
    r = data[64:64 + 1148]
    u = lambda o: struct.unpack_from('<I', r, o)[0]
    print('menu version %d bytes %d phase %d error %d pid %d owner %d' % (u(0), u(4), u(8), u(12), u(16), u(20)))
    print('registry_added %d removed %d factory_calls %d rejected %d view_live %d' %
          (u(36), u(40), u(48), u(52), u(68)))
    return 0


raise SystemExit(main())
