"""Deploy files to /usr/lib safely: drop the stale hibernate image first, then write,
flush the write-back cache, verify, and cold-boot."""
import hashlib
import os
import sys
import time

ROOT = r'C:\Deepseek document\a7r3_fw_v310'
sys.path.insert(0, os.path.join(ROOT, 'tools', 'svc'))
import svc_auto  # noqa: E402

ART = os.path.join(ROOT, 'dumps', 'deploy', 'artifacts')
CAP = os.path.join(ART, 'capture')


def find(name):
    for d in (ART, CAP, os.path.join(ART, 'touch')):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    raise SystemExit('missing ' + name)


def sh(cmd, timeout=40):
    line = svc_auto.send(cmd, 'sh!', timeout)
    print('$', cmd, '=>', line)
    return line


def main(names, boot=True):
    # 1) drop any saved image / pending write-back first, so nothing stale survives
    sh('sh! echo 1 > /sys/power/image_drop; dmesg | busybox tail -1')
    time.sleep(1)
    svc_auto.send('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt', 'sh!', 30)
    sh('sh! mount -o remount,rw /usr')
    want = {}
    for name in names:
        local = find(name)
        want[name] = hashlib.sha1(open(local, 'rb').read()).hexdigest()
        remote = '/tmp_bt/n_%d' % (abs(hash(name)) % 100000)
        print(svc_auto.send('push "%s" %s' % (local.replace('\\', '/'), remote), 'push', 90))
        sh('sh! cp %s /usr/lib/%s; chmod 0555 /usr/lib/%s' % (remote, name, name))
    sh('sh! sync; sleep 6; sync')
    got = {}
    for name in names:
        out = sh('sh! busybox sha1sum /usr/lib/%s' % name)
        got[name] = (out or '').split()[-3] if out else ''
    ok = True
    for name in names:
        same = want[name] in (got.get(name) or '')
        print('%-40s expected %s got %s %s' % (name, want[name][:16], (got.get(name) or '')[:16], 'OK' if same else 'MISMATCH'))
        ok = ok and same
    if not ok:
        print('verify failed; not rebooting')
        return 1
    time.sleep(2)
    sh('sh! sync; sleep 4; sync')
    sh('sh! echo 1 > /sys/power/image_drop; dmesg | busybox tail -1')
    time.sleep(1)
    try:
        svc_auto.send('sh! sync; reboot', 'sh!', 8)
    except Exception as e:  # noqa: BLE001
        print('reboot sent', type(e).__name__)
    return 0


raise SystemExit(main(sys.argv[1:] or ['liba7r_menu_product_v21.so']))
