"""External-host PTP/IP focus-bracket driver (PC now; phone app is a later port of this core).

  python tools/ptp/bracket.py --host 192.168.122.1 --frames 8 --step 3
  python tools/ptp/bracket.py --sim --frames 5                 # offline demo vs SimCamera
  python tools/ptp/bracket.py --sim --frames 9 --step 7 --stop-nochange   # infinity auto-stop
  python tools/ptp/bracket.py --sim --frames 4 --dry-run       # peaking preview, no shutter
  python tools/ptp/bracket.py --sim --frames 4 --rewind        # return focus to start

Camera in Wi-Fi remote mode (Ctrl w/ Smartphone). Per frame: capture -> wait ObjectAdded
(fallback poll ObjectInMemory) -> optional interval -> focus step. --stop-nochange ends the
sequence when the reported focus distance (0xD24C) stops moving (infinity / limit). --rewind
sends the inverse steps afterwards. --dry-run skips the shutter for a peaking preview.
Fusion stays on PC (tools/dof/stack.py). No camera firmware/module involvement.
"""
import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ptpip import PtpIpClient  # noqa: E402


def _retry(client, fn):
    try:
        return fn()
    except (ConnectionError, TimeoutError, OSError):
        client.reconnect()
        return fn()


def run(client, frames, step, settle, interval=0.0, rewind=False, dry_run=False, stop_nochange=False):
    if not _retry(client, lambda: client.set_focus_mode(True)):
        raise SystemExit('could not set MF mode')
    steps_done = 0
    prev = client.focus_distance() if stop_nochange else None
    same = 0
    for i in range(frames):
        if not dry_run:
            if not _retry(client, client.capture):
                raise SystemExit('capture %d rejected' % i)
            try:
                client.wait_object_added(timeout=15)
            except TimeoutError:
                end = time.time() + 15
                while time.time() < end and client.object_in_memory():
                    time.sleep(0.2)
        time.sleep(interval if interval else settle)
        if i + 1 >= frames:
            break
        if stop_nochange:
            d = client.focus_distance()
            same = same + 1 if d == prev else 0
            prev = d
            if same >= 2:
                print('focus distance unchanged twice -> auto-stop at frame %d' % (i + 1), flush=True)
                break
        if not _retry(client, lambda: client.focus_step(step)):
            raise SystemExit('focus step %d rejected' % i)
        steps_done += 1
        print('frame %d/%d done' % (i + 1, frames), flush=True)
    if rewind and steps_done:
        for _ in range(steps_done):
            client.focus_step(-step)
        print('rewound %d steps' % steps_done, flush=True)
    client.set_focus_mode(False)
    return steps_done


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--host', default='192.168.122.1')
    ap.add_argument('--port', type=int, default=15740)
    ap.add_argument('--frames', type=int, default=8)
    ap.add_argument('--step', type=int, default=3, help='signed: +1/3/7 farther, -1/3/7 nearer')
    ap.add_argument('--settle', type=float, default=0.3)
    ap.add_argument('--interval', type=float, default=0.0, help='seconds between frames (flash recharge)')
    ap.add_argument('--rewind', action='store_true', help='return focus to start after the sequence')
    ap.add_argument('--dry-run', action='store_true', help='step without shutter (peaking preview)')
    ap.add_argument('--stop-nochange', action='store_true', help='auto-stop when focus distance stops moving')
    ap.add_argument('--sim', action='store_true', help='run against the offline SimCamera')
    a = ap.parse_args()
    if a.sim:
        from simcamera import SimCamera
        sim = SimCamera()
        port = sim.start()
        c = PtpIpClient('127.0.0.1', port)
        try:
            c.connect()
            n = run(c, a.frames, a.step, a.settle, a.interval, a.rewind, a.dry_run, a.stop_nochange)
            print('sim: captures=%d steps=%s dist=%d' % (sim.captures, sim.steps, sim.focus_dist))
        finally:
            c.close()
            sim.stop()
        return
    c = PtpIpClient(a.host, a.port)
    print('connecting to %s:%d ...' % (a.host, a.port), flush=True)
    print('camera:', c.connect(), flush=True)
    try:
        run(c, a.frames, a.step, a.settle, a.interval, a.rewind, a.dry_run, a.stop_nochange)
    finally:
        c.close()
    print('BRACKET DONE', flush=True)


if __name__ == '__main__':
    main()
