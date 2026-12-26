import os
import sys

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

ART = os.path.join(svc_auto.ROOT, 'dumps', 'deploy', 'artifacts')
r.sh('sh! mount -t tmpfs -o size=4m,mode=0755 tmpfs /tmp_bt; ls -d /tmp_bt')
line = svc_auto.send('push "%s" /tmp_bt/cand' % os.path.join(ART, 'libIMDB.candidate.so').replace("\\", "/"), "push", 60)
print(line)
r.sh('sh! ls -l /tmp_bt/cand /sys/power/image_dev /sys/power/image_mode; cat /sys/power/image_mode')
r.sh('sh! mount -o remount,rw /usr; grep usr /proc/mounts')
r.sh('sh! cp /tmp_bt/cand /usr/lib/libIMDB.a7r-cand.so; chown 57285:1000 /usr/lib/libIMDB.a7r-cand.so')
r.sh('sh! chmod 0555 /usr/lib/libIMDB.a7r-cand.so; sync; ls -li /usr/lib/libIMDB.a7r-cand.so')
r.sh('sh! mv /usr/lib/libIMDB.a7r-cand.so /usr/lib/libIMDB.so; ls -li /usr/lib/libIMDB.so')
r.sh('sh! sync; ls -l /usr/lib/libIMDB.so')
