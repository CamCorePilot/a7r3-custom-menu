import os
import sys
sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

WORK = svc_auto.WORK
BLOCKS = [204289, 3601, 8710, 8712, 63331]


def pull(remote, name):
    local = os.path.join(WORK, name)
    if os.path.exists(local):
        os.remove(local)
    line = svc_auto.send('pull %s "%s"' % (remote, local.replace("\\", "/")), "pull", 60)
    ok = os.path.exists(local)
    print("pull", remote, "->", name, "OK" if ok else "FAIL", line)


for blk in BLOCKS:
    cmd = 'sh! dd if=/dev/nflasha15 of=/tmp/d%d.bin bs=1024 skip=%d count=1 2>/dev/null' % (blk, blk)
    r.sh(cmd)
    pull('/tmp/d%d.bin' % blk, 'dir_%d.bin' % blk)
