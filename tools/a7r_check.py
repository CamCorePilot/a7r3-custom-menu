"""Post-boot state check: libIMDB, owner records, loaded modules, guard trace."""
import os
import re
import struct
import sys

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto
import a7r_run as r

WORK = svc_auto.WORK
DIR = '/tmp/a7r3-startup-full-v14'


def pull(remote, name):
    local = os.path.join(WORK, name)
    if os.path.exists(local):
        os.remove(local)
    try:
        svc_auto.send('pull %s "%s"' % (remote, local.replace("\\", "/")), "pull", 60)
    except Exception:  # noqa: BLE001
        return None
    return local if os.path.exists(local) else None


def main():
    boot = r.sh('sh! cat /proc/sys/kernel/random/boot_id').strip()
    print('boot_id', boot)
    r.sh('sh! cat /proc/uptime; dmesg | busybox grep -c "PM: resume"')
    r.sh('sh! ls -li /usr/lib/libIMDB.so')
    r.sh('sh! ls -l %s' % DIR)
    r.sh('sh! cat /tmp/bootlog')
    r.sh('sh! busybox grep -o "liba7r[a-z_0-9.]*" /proc/[0-9]*/maps | busybox sort | busybox uniq -c')
    r.sh('sh! busybox grep -o "libIMDB[^ ]*" /proc/[0-9]*/maps | busybox sort | busybox uniq -c')

    rep = pull('%s/report-%s.bin' % (DIR, boot), 'report.bin')
    if rep:
        d = open(rep, 'rb').read()
        rep2 = d[160:]
        u = lambda o: struct.unpack_from('<I', rep2, o)[0]
        base = 320 * 4
        names = ('abi bytes stage error provider pins accepted last_rc ui_tid ui_start ui_base '
                 'ui_manager source_stopped audio_stopped menu_parked finish_error finish_stage '
                 'observer_stopped').split()
        print('owner: phase=%d error=%d ready=%d created=%d' % (u(12), u(16), u(8), u(28)))
        fb = {n: u(base + i * 4) for i, n in enumerate(names)}
        print('fb:', {k: fb[k] for k in ('stage', 'error', 'provider', 'pins', 'accepted', 'last_rc')})
        print('ap phase=%d error=%d stage=%d' % (u(512 + 4 * 4), u(512 + 5 * 4), u(512 + 3 * 4)))
        print('mp phase=%d error=%d stage=%d' % (u(832 + 4 * 4), u(832 + 5 * 4), u(832 + 3 * 4)))
        print('ready_status', [u(304 + i) for i in range(4)])
    fail = pull('%s/failure-%s.bin' % (DIR, boot), 'failure.bin')
    if fail:
        f = open(fail, 'rb').read()
        print('failure code', struct.unpack_from('<I', f, 132)[0], 'pid', struct.unpack_from('<I', f, 120)[0])


main()
