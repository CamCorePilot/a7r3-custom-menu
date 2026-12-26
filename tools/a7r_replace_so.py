"""Replace mapped .so files on the camera safely: write NAME.new, verify sha1, rename over NAME, then cold-boot.

  python tools/a7r_replace_so.py NAME LOCAL [NAME LOCAL ...]
e.g. liba7r_menu_product_v21.so build\\ui-x\\liba7r_menu_product_v21.so liba7r_menu_product_v21.so.good build\\ui-y\\liba7r_menu_product_v21.so
Nothing is renamed over a target unless its upload verified; any failure aborts before the reboot.
"""
import hashlib
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VENV_PY = os.path.join(ROOT, '.venv', 'Scripts', 'python.exe')
# the USB client needs the venv's pycryptodome; the system python used to die on `import svc_auto` before touching the camera (2026-12-10)
if os.path.exists(VENV_PY) and os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(VENV_PY):
    sys.exit(subprocess.call([VENV_PY] + sys.argv))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

args = sys.argv[1:]
if len(args) < 2 or len(args) % 2:
    sys.exit(__doc__)
PAIRS = [(args[i], os.path.abspath(args[i + 1])) for i in range(0, len(args), 2)]  # the daemon resolves relative paths against its own work dir
SHA = {local: hashlib.sha1(open(local, 'rb').read()).hexdigest() for _, local in PAIRS}
for name, local in PAIRS:
    print('local', name, local, 'sha1', SHA[local])


def sh(cmd, timeout=45):
    line = svc_auto.send(cmd, 'sh!', timeout)
    print('$', cmd, '=>', line)
    return line or ''


if not (svc_auto.in_service_mode() and os.path.exists(os.path.join(svc_auto.WORK, 'daemon.lock'))):
    svc_auto.restore_driver()
    print('daemon', svc_auto.start_daemon())
    time.sleep(2)
    print(svc_auto.send('term on', 'term', 20))

sh('sh! echo 1 > /sys/power/image_drop; dmesg | busybox tail -1')   # drop first: a later drop would discard cached writes
sh('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
sh('sh! mount -o remount,rw /usr')
# /usr is a small flash partition: a half-written .new was the cause of "upload hash mismatch" on 2026-12-12
probe = sh('sh! dd if=/dev/zero of=/usr/lib/.a7spacetest bs=1k count=8 2>&1 | busybox tail -1', 40)
sh('sh! rm -f /usr/lib/.a7spacetest')
if '8+0' not in (probe or ''):
    sys.exit('no space on /usr (8 KB test write failed: %r); nothing was replaced and the camera was not rebooted' % (probe,))
STAGE = '/tmp_bt/stage_%d_%d' % (int(time.time()), os.getpid())   # a fixed name read stale content under stacked tmpfs mounts
for name, local in PAIRS:
    print('current', name, sh('sh! busybox sha1sum /usr/lib/%s' % name))
    pushed = svc_auto.send('push "%s" %s' % (local.replace('\\', '/'), STAGE), 'push', 90)
    print(pushed)
    if not pushed or ' OK ' not in pushed:
        sys.exit('push failed for %s; nothing was replaced and the camera was not rebooted' % name)
    sh('sh! rm -f /usr/lib/%s.new; cp %s /usr/lib/%s.new; chmod 0555 /usr/lib/%s.new' % (name, STAGE, name, name))
    if SHA[local] not in sh('sh! busybox sha1sum /usr/lib/%s.new' % name):
        sh('sh! rm -f /usr/lib/%s.new' % name)
        sys.exit('upload hash mismatch for %s (check /usr free space and the ext2 state); not renaming, not rebooting' % name)
    sh('sh! sync')
    time.sleep(3)
    sh('sh! mv /usr/lib/%s.new /usr/lib/%s; sync' % (name, name))
    time.sleep(3)
    if SHA[local] not in sh('sh! busybox sha1sum /usr/lib/%s; ls -l /usr/lib/%s' % (name, name)):
        sys.exit('MISMATCH after rename of %s; not rebooting' % name)
    print('match', name)
time.sleep(4)
# Without this marker the boot watchdog in /etc/profile restores .good over the module we just installed.
sh('sh! echo 1 > /tmp/a7r_menu_ok; sync; ls -l /tmp/a7r_menu_ok')
sh('sh! sync')
try:
    svc_auto.send('sh! sync; reboot', 'sh!', 8)
except Exception as e:  # noqa: BLE001
    print('reboot sent', type(e).__name__)
