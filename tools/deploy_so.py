"""Deploy a menu .so to the camera safely: NAME.new + sha1 gate + atomic mv, then reboot.

  python tools/deploy_so.py LOCAL_SO [--name liba7r_menu_product_v21.so] [--check] [--no-reboot] [--direct]

Path change 2026-12-12: the old in-place `cat >` truncated the mapped .so, crashed the module and
relied on the watchdog reboot; every deploy tore ext2 metadata (the week's fake ENOSPC). /usr
allocation works again after the 50-block repair, so the safe path is back: push /tmp_bt -> cp
/usr/lib/NAME.new -> sha1 verify -> mv (atomic rename, running module keeps its old inode) -> boot
marker -> sync -> /usr back to ro -> reboot. Any failure aborts WITHOUT rebooting; the running
module is never truncated, so no crash/watchdog cycle is expected.
"""
import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV_PY = ROOT / '.venv' / 'Scripts' / 'python.exe'
sys.path.insert(0, str(ROOT / 'tools' / 'svc'))

NAME = 'liba7r_menu_product_v21.so'


def ensure_session(force=False):
    import svc_auto
    if force or not (svc_auto.in_service_mode() and os.path.exists(svc_auto.LOCK)):
        try:
            svc_auto.restore_driver()
        except Exception:  # noqa: BLE001
            pass
        svc_auto.start_daemon()
        time.sleep(1)


def call(cmd, verb, t=8):
    import svc_auto
    for i in range(3):
        r = svc_auto.send(cmd, verb, t)
        if r and ' OK ' in r:
            print('  ok  ', cmd[:70], flush=True)
            return r
        print('  retry', i + 1, cmd[:70], flush=True)
        ensure_session(force=(i >= 1))
    raise SystemExit('FAILED after 3 attempts: %s' % cmd)


def check(name, want, send):
    r = send('sh! busybox sha1sum /usr/lib/%s' % name, 'sh!', 6)
    if not (r and ' OK ' in r):
        raise SystemExit('cannot read sha1 of /usr/lib/%s on the camera' % name)
    ok = want in r
    print('MATCH' if ok else 'DIFFERENT (on camera: %s)' % r.split()[-2], flush=True)
    return ok


def deploy(local, name, want, send, sleep=time.sleep, reboot=True, now=time.time, reboot_send=None):
    def sh(cmd, t=10):
        r = send('sh! ' + cmd, 'sh!', t)
        if not (r and ' OK ' in r):
            raise SystemExit('FAILED: %s -> %r; aborted, no reboot' % (cmd, r))
        return r

    try:
        sh('mount | busybox grep tmp_bt || mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
        sh('mount -o remount,rw /usr')
        kb = (local.stat().st_size + 1023) // 1024
        r = sh('dd if=/dev/zero of=/usr/lib/.a7spacetest bs=1k count=%d 2>&1 | busybox tail -1' % kb, 40)
        sh('rm -f /usr/lib/.a7spacetest')
        if '%d+0' % kb not in r:
            raise SystemExit('no /usr space (%r); nothing replaced, no reboot' % r)
        stage = '/tmp_bt/d%d_%d.so' % (int(now()), os.getpid())
        r = send('push "%s" %s' % (local.as_posix(), stage), 'push', 30)
        if not (r and ' OK ' in r):
            raise SystemExit('push failed; nothing replaced, no reboot')
        # the svc sh! channel caps command lines at 200 chars: keep each step separate
        sh('rm -f /usr/lib/%s.new' % name)
        sh('cp %s /usr/lib/%s.new' % (stage, name))
        sh('chmod 0555 /usr/lib/%s.new' % name)
        r = sh('busybox sha1sum /usr/lib/%s.new' % name)
        if want not in r:
            raise SystemExit('sha1 mismatch on %s.new; not renaming, no reboot' % name)
        sh('sync')
        sleep(2)
        sh('mv /usr/lib/%s.new /usr/lib/%s; sync' % (name, name))
        sleep(2)
        r = sh('busybox sha1sum /usr/lib/%s' % name)
        if want not in r:
            raise SystemExit('sha1 mismatch after rename of %s; not rebooting' % name)
        sh('echo 1 > /tmp/a7r_menu_ok')  # boot watchdog keeps the new file instead of restoring .good
        sh('sync')
        sh('mount -o remount,ro /usr')
        if reboot:
            try:
                # raw send: the camera drops the link mid-command, retries would stall on session rebuild
                (reboot_send or send)('sh! sync; reboot', 'sh!', 8)
            except BaseException:  # noqa: BLE001
                pass
        print('DEPLOYED' if reboot else 'STAGED (not rebooted yet)', name, want, flush=True)
    except BaseException:
        # fail safe: drop any stray .new, put /usr back to ro; never reboot from here
        raw = reboot_send or send
        try:
            raw('sh! rm -f /usr/lib/%s.new' % name, 'sh!', 6)
            raw('sh! mount -o remount,ro /usr', 'sh!', 6)
        except BaseException:  # noqa: BLE001
            pass
        raise


def _make_direct_send(session):
    """将 Senser 直连会话适配为 deploy()/check() 使用的 send(cmd, verb, timeout) 接口。"""
    def send(cmd, verb, timeout=10):
        if verb == 'push':
            rest = cmd[5:].lstrip()
            if rest.startswith('"'):
                end = rest.index('"', 1)
                local, remote = rest[1:end], rest[end + 1:].strip()
            else:
                local, remote = rest.split(None, 1)
            n = session.push(local, remote)
            return '[direct] OK push %d bytes' % n
        if verb == 'sh!':
            out = session.run(cmd[4:], timeout=timeout, force=True)
            print('  SH:', cmd[4:], '->', out.strip(), flush=True)
            return '[direct] OK sh! %s' % out
        if cmd == 'term on':
            session.term_on()
            return '[direct] OK term on'
        raise ValueError('unsupported direct command: %s' % cmd)
    return send


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    flags = [a for a in sys.argv[1:] if a.startswith('--')]
    if not args:
        raise SystemExit(__doc__)
    local = Path(args[0]).resolve()
    name = NAME
    if '--name' in flags:
        name = args[1]
    want = hashlib.sha1(local.read_bytes()).hexdigest()
    print('local', local.name, want, flush=True)
    if '--direct' in flags:
        sys.path.insert(0, str(ROOT / 'tools'))
        import svc_direct
        session = svc_direct.open_direct_session()
        reboot = '--no-reboot' not in flags
        ok_done = False
        try:
            send = _make_direct_send(session)
            time.sleep(0.3)
            send('term on', 'term', 6)
            if '--check' in flags:
                check(name, want, send)
                return
            send('sh! busybox sha1sum /usr/lib/%s.good' % name, 'sh!', 10)
            deploy(local, name, want, send, reboot=reboot, reboot_send=send)
            ok_done = True
        finally:
            try:
                if not (ok_done and reboot):
                    session.term_off()
                    session.close(leave_service_mode=True)
                else:
                    session.backend.close()
            except BaseException:  # noqa: BLE001
                pass
        return
    ensure_session()
    call('term on', 'term', 6)
    if '--check' in flags:
        check(name, want, call)
        return
    import svc_auto
    deploy(local, name, want, call, reboot='--no-reboot' not in flags, reboot_send=svc_auto.send)


if __name__ == '__main__':
    if VENV_PY.exists() and os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(str(VENV_PY)):
        sys.exit(subprocess.call([str(VENV_PY)] + sys.argv))
    main()
