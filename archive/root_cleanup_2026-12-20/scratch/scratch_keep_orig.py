import hashlib
import os
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

ORIG = os.path.abspath(r'build\owner-base\liba7r_startup_full_v14.so').replace('\\', '/')
print('orig sha256', hashlib.sha256(open(ORIG, 'rb').read()).hexdigest()[:16], os.path.getsize(ORIG))
print('enter', svc_auto.start_daemon())
time.sleep(1)
print('term', svc_auto.send('term on', 'term', 30))
print(svc_auto.send('sh! mount -o remount,rw /usr', 'sh!', 30))
print(svc_auto.send('sh! mount -t tmpfs -o size=4m,mode=0755 tmpfs /tmp_bt', 'sh!', 30))
svc_auto.send('push "%s" /tmp_bt/owner_orig.so' % ORIG, 'push', 90)
print(svc_auto.send('sh! cp /tmp_bt/owner_orig.so /usr/lib/liba7r_startup_full_v14.so.orig; chmod 0555 /usr/lib/liba7r_startup_full_v14.so.orig', 'sh!', 60))
print(svc_auto.send('sh! sync', 'sh!', 30))
print(svc_auto.send('sh! ls -l /usr/lib/liba7r_startup_full_v14.so /usr/lib/liba7r_startup_full_v14.so.orig', 'sh!', 30))
print(svc_auto.send('sh! sync; grep usr /proc/mounts', 'sh!', 25))
