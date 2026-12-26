"""Install files from dumps/deploy/artifacts into /usr/lib, then cold-reboot the camera.

  python tools/a7r_deploy.py <name> [<name> ...]
"""
import os
import sys

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

ROOT = svc_auto.ROOT
ART = os.path.join(ROOT, 'dumps', 'deploy', 'artifacts')
CAP = os.path.join(ART, 'capture')


def find(name):
    for d in (ART, CAP, os.path.join(ART, 'touch')):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    raise SystemExit('not found: %s' % name)


def install(names, reboot=True):
    svc_auto.send('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt', "sh!", 25)
    r.sh('sh! mount -o remount,rw /usr; grep usr /proc/mounts')
    for name in names:
        local = find(name)
        remote = '/tmp_bt/x_%d' % (abs(hash(name)) % 100000)
        line = svc_auto.send('push "%s" %s' % (local.replace("\\", "/"), remote), "push", 90)
        print(line)
        r.sh('sh! cp %s /usr/lib/%s && chmod 0555 /usr/lib/%s' % (remote, name, name))
    r.sh('sh! sync; ls -l /usr/lib/liba7r*.so /usr/lib/libIMDB.so')
    if reboot:
        r.sh('sh! busybox sha1sum /usr/lib/liba7r*.so /usr/lib/libIMDB.so')
        r.sh('sh! echo 1 > /sys/power/image_drop; dmesg | busybox tail -1')
        try:
            r.sh('sh! sync; reboot', timeout=8)
        except Exception as e:  # noqa: BLE001
            print('reboot sent: %s' % type(e).__name__)


if __name__ == '__main__':
    install(sys.argv[1:], reboot=True)
