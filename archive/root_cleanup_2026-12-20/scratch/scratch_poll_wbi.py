import os
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

WORK = svc_auto.WORK


def read_entry():
    """Pull /usr/lib's first dir block and return (ino, name) of libIMDB.so on the raw device."""
    local = os.path.join(WORK, 'poll_dir.bin')
    if os.path.exists(local):
        os.remove(local)
    line = svc_auto.send('pull /tmp/d204289.bin "%s"' % local.replace("\\", "/"), "pull", 60)
    if not os.path.exists(local):
        return None
    d = open(local, 'rb').read()
    o = 0
    while o + 8 <= len(d):
        n_in, rec_len, name_len, ftype = struct.unpack_from('<IHBB', d, o)
        if rec_len < 8 or o + rec_len > len(d):
            break
        name = d[o + 8:o + 8 + name_len].decode('latin1')
        if name == 'libIMDB.so':
            return n_in
        o += rec_len
    return -1


for i in range(14):
    r.sh('sh! dd if=/dev/nflasha15 of=/tmp/d204289.bin bs=1024 skip=204289 count=1 2>/dev/null; sync')
    print('%s iter %d flash_inode=%s' % (time.strftime('%H:%M:%S'), i, read_entry()), flush=True)
    time.sleep(12)
