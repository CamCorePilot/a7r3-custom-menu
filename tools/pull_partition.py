"""Read-only chunked pull of a camera partition into a local image (no writes to the partition).

  python tools/pull_partition.py /dev/nflasha15 dumps/usr_img [--chunk-mb 4]

Each chunk: dd if=DEV of=/tmp_bt/chunk.bin bs=1M skip=N count=C (read-only on the device, write only
to the tmpfs), then service-pull it back. Chunks are concatenated locally. Resumable: existing chunk
files of the right size are skipped.
"""
import hashlib
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools' / 'svc'))
import svc_auto  # noqa: E402

DEV = sys.argv[1] if len(sys.argv) > 1 else '/dev/nflasha15'
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else 'dumps/usr_img')
CHUNK = int(sys.argv[3]) if len(sys.argv) > 3 else 4
TOTAL_MB = 200  # nflasha15: 204801 blocks * 1024


def send(cmd, verb, t=10, tries=3):
    for i in range(tries):
        r = svc_auto.send(cmd, verb, t)
        if r and ' OK ' in r:
            return r
        if not (svc_auto.in_service_mode() and os.path.exists(svc_auto.LOCK)):
            try:
                svc_auto.restore_driver()
            except Exception:  # noqa: BLE001
                pass
            svc_auto.start_daemon()
            time.sleep(1)
    raise SystemExit('failed: ' + cmd)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    if not (svc_auto.in_service_mode() and os.path.exists(svc_auto.LOCK)):
        svc_auto.restore_driver()
        svc_auto.start_daemon()
        time.sleep(1)
    send('term on', 'term', 6)
    # send() returns only the first output line, so grep for the mount instead of scanning `mount`
    if 'tmp_bt' not in (send('sh! mount | busybox grep tmp_bt', 'sh!', 8) or ''):
        send('sh! mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt', 'sh!', 6)
    else:
        send('sh! mount -o remount,size=8m /tmp_bt', 'sh!', 6)   # post-reboot default mount is only 1 MB
    n = (TOTAL_MB + CHUNK - 1) // CHUNK
    prev = None
    for i in range(n):
        part = OUT / ('part_%03d.bin' % i)
        want = min(CHUNK, TOTAL_MB - i * CHUNK) * 1024 * 1024
        if part.exists() and part.stat().st_size == want:
            prev = hashlib.sha1(part.read_bytes()).hexdigest()
            continue
        # a timed-out dd leaves the PREVIOUS chunk in chunk.bin; rm first so a stale pull cannot pass
        dd = ('sh! rm -f /tmp_bt/chunk.bin; dd if=%s of=/tmp_bt/chunk.bin bs=1024 skip=%d count=%d'
              % (DEV, i * CHUNK * 1024, CHUNK * 1024))
        for attempt in range(5):
            send(dd, 'sh!', 30)
            stale = Path(svc_auto.WORK) / part.name   # pull refuses to overwrite an existing local
            if stale.exists():
                stale.unlink()
            r = svc_auto.send('pull /tmp_bt/chunk.bin %s' % part.name, 'pull', 60)
            src = Path(svc_auto.WORK) / part.name
            if not (r and ' OK ' in r and src.exists() and src.stat().st_size == want):
                print('  chunk %d pull fail: r=[%s] exist=%s size=%s' % (
                    i, (r or 'NONE')[:120], src.exists(),
                    src.stat().st_size if src.exists() else -1), flush=True)
                time.sleep(1)
                continue
            data = src.read_bytes()
            h = hashlib.sha1(data).hexdigest()
            # guards against the skip-not-honoured failure mode (every chunk == chunk 0)
            if i == 0 and data[1024 + 56:1024 + 58] != b'\x53\xef':
                print('chunk 0: no ext2 magic, retrying', flush=True)
                time.sleep(1)
                continue
            if i > 0 and h == prev:
                print('chunk %d identical to previous, retrying' % i, flush=True)
                time.sleep(1)
                continue
            src.replace(part)
            prev = h
            print('chunk %d/%d ok %s' % (i + 1, n, h[:10]), flush=True)
            break
        else:
            raise SystemExit('pull failed for chunk %d' % i)
    img = OUT.with_suffix('.img')
    parts = [(OUT / ('part_%03d.bin' % i)).read_bytes() for i in range(n)]
    with open(img, 'wb') as o:
        o.write(b''.join(parts))
    uniq = len({hashlib.sha1(p).hexdigest() for p in parts})
    print('IMAGE', img, img.stat().st_size, 'unique_chunks=%d/%d' % (uniq, n), flush=True)
    if uniq * 4 < n:
        print('WARNING: too many identical chunks - assembly likely wrong, DO NOT USE', flush=True)


if __name__ == '__main__':
    main()
