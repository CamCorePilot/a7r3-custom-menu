import os
import struct
import sys

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

WORK = svc_auto.WORK
r.sh('sh! dd if=/dev/nflasha15 of=/tmp/e.bin bs=1024 skip=204289 count=1 2>/dev/null; busybox sha1sum /tmp/e.bin')
local = os.path.join(WORK, 'e2.bin')
if os.path.exists(local):
    os.remove(local)
svc_auto.send('pull /tmp/e.bin "%s"' % local.replace("\\", "/"), "pull", 60)
d = open(local, 'rb').read()
o = 0
names = {}
while o + 8 <= len(d):
    n_in, rec_len, name_len, ftype = struct.unpack_from('<IHBB', d, o)
    if rec_len < 8 or o + rec_len > len(d):
        break
    nm = d[o + 8:o + 8 + name_len].decode('latin1')
    if n_in:
        names[nm] = n_in
    o += rec_len
print('RAW libIMDB.so ->', names.get('libIMDB.so'))
r.sh('sh! ls -li /usr/lib/libIMDB.so /usr/lib/libIMDB.a7r-cand.so 2>&1')
r.sh('sh! mount -o remount,rw /usr; ls -li /usr/lib/libIMDB.so; mount -o remount,ro /usr 2>&1')
