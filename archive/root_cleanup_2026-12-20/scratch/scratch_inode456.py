import os
import struct
import sys

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

WORK = svc_auto.WORK
r.sh('sh! dd if=/dev/nflasha15 of=/tmp/i456.bin bs=1024 skip=180272 count=1 2>/dev/null')
local = os.path.join(WORK, 'i456.bin')
if os.path.exists(local):
    os.remove(local)
svc_auto.send('pull /tmp/i456.bin "%s"' % local.replace("\\", "/"), "pull", 60)
d = open(local, 'rb').read()
for ino in (45598, 45599, 45600):
    off = ((ino - 1) % 2056) * 128 - (180272 * 1024 - 180227 * 1024)
    mode, uid, size, at, ct, mt, dt, gid, links, b512, flags = struct.unpack_from('<HHIIIIIHHII', d, off)
    print(ino, 'mode', oct(mode), 'size', size, 'links', links, 'mtime', mt, 'uid', uid, 'gid', gid)
