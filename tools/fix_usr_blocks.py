"""Write back ONLY the changed metadata blocks of the repaired /usr image (targeted, minimal risk).

  python tools/fix_usr_blocks.py [--blocks build/tmp/fsfix/blocks.txt] [--dev /dev/nflasha15] [--no-reboot]

Safety order: verify session -> remount /usr ro (kernel must not write behind us) -> push+dd each
1KB block with conv-less seek (block devices cannot truncate) -> sync -> reboot so the kernel
re-reads the repaired metadata. Any failed block aborts BEFORE the reboot; the pristine full-image
backup (dumps/usr_img.img) remains the rollback path.
"""
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'svc'))
import svc_auto  # noqa: E402

BLOCKS = Path(sys.argv[sys.argv.index('--blocks') + 1]).resolve() if '--blocks' in sys.argv else (ROOT / 'build/tmp/fsfix/blocks.txt').resolve()
DEV = sys.argv[sys.argv.index('--dev') + 1] if '--dev' in sys.argv else '/dev/nflasha15'


def send(cmd, verb, t=10, tries=3):
    for i in range(tries):
        r = svc_auto.send(cmd, verb, t)
        if r and ' OK ' in r:
            return r
        print('  retry', i + 1, cmd[:60], flush=True)
        if not (svc_auto.in_service_mode() and os.path.exists(svc_auto.LOCK)):
            try:
                svc_auto.restore_driver()
            except Exception:  # noqa: BLE001
                pass
            svc_auto.start_daemon()
            time.sleep(1)
    raise SystemExit('FAILED: ' + cmd)


def main():
    nums = [int(x) for x in BLOCKS.read_text().split()]
    print('blocks to write:', len(nums), flush=True)
    if not (svc_auto.in_service_mode() and os.path.exists(svc_auto.LOCK)):
        svc_auto.restore_driver()
        svc_auto.start_daemon()
        time.sleep(1)
    send('term on', 'term', 6)
    print('before:', send('sh! busybox sha1sum /usr/lib/liba7r_menu_product_v21.so', 'sh!', 8), flush=True)
    send('sh! mount -o remount,ro /usr', 'sh!', 8)
    send('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt', 'sh!', 8)
    for n in nums:
        local = BLOCKS.parent / ('blk_%06d.bin' % n)
        send('push "%s" /tmp_bt/blk.bin' % local.as_posix(), 'push', 20)
        send('sh! dd if=/tmp_bt/blk.bin of=%s bs=1024 seek=%d count=1' % (DEV, n), 'sh!', 10)
    print('all blocks written; syncing', flush=True)
    send('sh! sync', 'sh!', 15)
    if '--no-reboot' not in sys.argv:
        svc_auto.send('sh! sync; reboot', 'sh!', 5)
        print('reboot sent', flush=True)
    print('DONE', flush=True)


if __name__ == '__main__':
    main()
