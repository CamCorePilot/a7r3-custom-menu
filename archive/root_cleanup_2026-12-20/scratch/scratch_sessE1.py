import os
import sys

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

ART = os.path.join(svc_auto.ROOT, 'dumps', 'deploy', 'artifacts')
RETIRED = 'libIMDB.a7r-retired-a7b3c5d9e1f2040618283a4c5e6f7081.so'

line = svc_auto.send('push "%s" /tmp/profile' % os.path.join(svc_auto.ROOT, 'dumps', 'deploy', 'profile_noguard').replace("\\", "/"), "push", 40)
print(line)
r.sh('sh! chmod 0444 /tmp/profile; cat /tmp/profile')
r.sh('sh! ls /proc/| busybox grep -c "^[0-9]*$"')
r.sh('sh! mount -o remount,rw /usr; grep usr /proc/mounts')
r.sh('sh! ls -li /usr/lib/%s /usr/lib/libIMDB.so' % RETIRED)
r.sh('sh! mv /usr/lib/%s /usr/lib/libIMDB.so; ls -li /usr/lib/libIMDB.so' % RETIRED)
r.sh('sh! busybox sha1sum /usr/lib/libIMDB.so; ls -l /usr/lib/libIMDB.so')
