"""Put a pristine factory libIMDB.so copy into /usr/lib as a self-contained rollback source."""
import hashlib
import os
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

SRC = os.path.join(ROOT, 'unpacked', 'firmware.tar_unpacked', '0700_part_image', 'dev',
                   'nflasha15_unpacked', 'lib', 'libIMDB.so')
NAME = 'libIMDB.a7r-factory.so'
raw = open(SRC, 'rb').read()
want = hashlib.sha1(raw).hexdigest()
print('factory', len(raw), 'sha256', hashlib.sha256(raw).hexdigest()[:16], 'sha1', want)


def sh(cmd, timeout=45):
    line = svc_auto.send(cmd, 'sh!', timeout)
    print('$', cmd, '=>', line)
    return line or ''


if not (svc_auto.in_service_mode() and os.path.exists(os.path.join(svc_auto.WORK, 'daemon.lock'))):
    svc_auto.restore_driver()
    print('daemon', svc_auto.start_daemon())
    time.sleep(2)
    print(svc_auto.send('term on', 'term', 20))

sh('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
sh('sh! mount -o remount,rw /usr')
print(svc_auto.send('push "%s" /tmp_bt/factory_imdb' % SRC.replace('\\', '/'), 'push', 90))
sh('sh! cp /tmp_bt/factory_imdb /usr/lib/%s; chmod 0555 /usr/lib/%s' % (NAME, NAME))
sh('sh! sync')
time.sleep(4)
out = sh('sh! busybox sha1sum /usr/lib/%s; ls -l /usr/lib/%s' % (NAME, NAME))
print('MATCH' if want in out else 'MISMATCH')
sh('sh! sync')
