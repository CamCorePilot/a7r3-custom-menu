import os
import sys
sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

WORK = svc_auto.WORK


def pull(remote, name):
    local = os.path.join(WORK, name)
    if os.path.exists(local):
        os.remove(local)
    line = svc_auto.send('pull %s "%s"' % (remote, local.replace("\\", "/")), "pull", 60)
    print("pull", remote, "->", name, line, os.path.getsize(local) if os.path.exists(local) else "MISSING")


r.sh('sh! dd if=/dev/nflasha15 of=/tmp/i49345.bin bs=1024 skip=196611 count=1 2>/dev/null; ls -l /tmp/i49345.bin')
pull('/tmp/i49345.bin', 'i49345_block.bin')
r.sh('sh! dd if=/dev/nflasha15 of=/tmp/i49385.bin bs=1024 skip=196616 count=1 2>/dev/null; ls -l /tmp/i49385.bin')
pull('/tmp/i49385.bin', 'i49385_block.bin')
r.sh('sh! dd if=/dev/nflasha15 of=/tmp/sb.bin bs=1024 skip=1 count=1 2>/dev/null; ls -l /tmp/sb.bin')
pull('/tmp/sb.bin', 'superblock.bin')
