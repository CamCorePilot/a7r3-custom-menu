"""PC USB-PTP focus bracket for Sony a7R3 (PC Remote; WinUSB driver via Zadig).

  python tools/ptp/usb_bracket.py --symmetric 2 --step 5 --settle 2.5

Symmetric mode (recommended): AF-lock the subject at 0 (camera in DMF), freeze with MF, then
  shot at 0; near pass: step -S and shoot, K times; move +S x K back to 0 (no shots);
  far pass: step +S and shoot, K times; move -S x K back to 0 (no shots); release MF (-> DMF).
  -> 2K+1 photos at -K*S .. +K*S, ending at the AF point.

Proven wire facts (real camera, 2026-12-13): OpenSession -> GetDeviceInfo -> Sony SDIO init
(0x9201 x3 / 0x9202) is mandatory (skipping GetDeviceInfo was our earlier USB3 "NAK" bug);
capture = 0xD2C2 press {2,0} then release {1,0}; focus = 0xD2D1 int16, + farther / - nearer;
step 1 is ignored, 2 min effective, 6 max safe, 7 goes nonlinear; MF on/off = 0xD2D2 {2,0}/{1,0};
focus mode cannot be written via 0x500A; property reads (0x1015/0x1016/0x9204) stall, so timing
is fixed and positions are counted, not measured. Raw files need --settle 3.5.
"""
import argparse
import struct
import time
from pathlib import Path

import usb.core
import usb.backend.libusb1 as libusb1

DLL = 'C:/tools/libusb/libusb-1.0.dll'


class UsbPtp:
    def __init__(self):
        be = libusb1.get_backend(find_library=lambda _: DLL)
        d = usb.core.find(idVendor=0x054C, idProduct=0x0C33, backend=be)
        if d is None:
            raise SystemExit('camera not found (PC Remote; WinUSB driver via Zadig?)')
        self.d = d
        try:
            d.set_configuration()
        except usb.core.USBError:
            pass
        usb.util.claim_interface(d, 0)
        self._clear()
        self.tid = 0

    def _clear(self):
        for ep in (0x02, 0x81):
            try:
                self.d.clear_halt(ep)
            except Exception:
                pass

    def _read_exact(self, n, timeout=20000):
        buf = bytearray()
        while len(buf) < n:
            chunk = self.d.read(0x81, min(n - len(buf), 1 << 20), timeout)
            if not len(chunk):
                raise SystemExit('bulk IN timeout')
            buf += chunk
        return bytes(buf)

    def op(self, code, params=(), payload=None, tries=2):
        last = None
        for _ in range(tries):
            self.tid += 1
            tid = self.tid
            pb = b''.join(struct.pack('<I', p) for p in params)
            try:
                self.d.write(0x02, struct.pack('<IHHI', 12 + len(pb), 1, code, tid) + pb, 2000)
                if payload is not None:
                    self.d.write(0x02, struct.pack('<IHHI', 12 + len(payload), 2, 0, tid) + payload, 2000)
                data = bytearray()
                while True:
                    h = self._read_exact(12, 5000)
                    ln, t, rc, _ = struct.unpack('<IHHI', h)
                    body = self._read_exact(ln - 12) if ln > 12 else b''
                    if t == 2:
                        data += body
                    elif t == 3:
                        return rc, bytes(data)
            except SystemExit:
                raise
            except Exception as e:  # noqa: BLE001
                last = e
                self._clear()
                time.sleep(0.3)
        raise SystemExit('PTP op 0x%04x failed: %s' % (code, last))

    def connect(self):
        rc, _ = self.op(0x1002, [1])
        if rc not in (0x2001, 0x201E):
            raise SystemExit('OpenSession 0x%04x' % rc)
        self.op(0x1001)  # GetDeviceInfo (required by this body)
        for c, p in ((0x9201, [1, 0, 0]), (0x9201, [2, 0, 0]), (0x9202, [0x12C, 0, 0]), (0x9201, [3, 0, 0])):
            rc, _ = self.op(c, p)
            if rc != 0x2001:
                raise SystemExit('SDIO init 0x%04x -> 0x%04x' % (c, rc))

    def mf(self, on):
        rc, _ = self.op(0x9207, [0xD2D2], bytes([2 if on else 1, 0]))
        return rc == 0x2001

    def af_half(self):
        self.op(0x9207, [0xD2C1], bytes([2, 0]))
        time.sleep(1.4)
        self.op(0x9207, [0xD2C1], bytes([1, 0]))

    def capture(self, press_ms=250):
        # S1/S2 emulation (works in MF): press then release
        rc, _ = self.op(0x9207, [0xD2C2], bytes([2, 0]))
        time.sleep(press_ms / 1000.0)
        self.op(0x9207, [0xD2C2], bytes([1, 0]))
        return rc == 0x2001

    def step(self, s):
        rc, _ = self.op(0x9207, [0xD2D1], struct.pack('<h', s))
        return rc == 0x2001

    def shooting_file_info(self):
        rc, blob = self.op(0x9209)
        if rc != 0x2001 or len(blob) < 8:
            return 0
        total = struct.unpack_from('<i', blob, 0)[0]
        i = 8
        seen = 0
        while i + 6 <= len(blob) and seen <= total:
            prop, dt = struct.unpack_from('<HH', blob, i)
            i += 4
            if dt == 0 or prop == 0:
                i += 4
                continue
            i += 2
            dsz = {1: 1, 2: 1, 3: 2, 4: 2, 5: 4, 6: 4, 7: 8, 8: 8, 9: 16, 10: 16}.get(dt & 0x0F, 1)
            val = None
            if dt <= 0x0A:
                i += dsz
                raw = blob[i:i + dsz]
                i += dsz
                val = int.from_bytes(raw, 'little', signed=(dt & 1) == 1)
            elif dt == 0xFFFF:
                n = blob[i]
                i += 1 + n * 2
            elif dt & 0x4000:
                n = struct.unpack_from('<I', blob, i)[0]
                i += 4 + dsz * n
            form = blob[i]
            i += 1
            if form == 1:
                i += 3 * dsz
            elif form == 2:
                n = struct.unpack_from('<H', blob, i)[0]
                i += 2 + n * dsz
            if prop == 0xD215 and val is not None:
                return val
            seen += 1
        return 0

    def wait_ready(self, timeout=90):
        end = time.time() + timeout
        while time.time() < end:
            v = self.shooting_file_info()
            if v & 0x8000:
                return v
            time.sleep(1.5)
        raise SystemExit('no transferable file appeared (0xD215 never set 0x8000)')

    def download_all(self, out_dir):
        """GetObjectInfo/GetObject on the fixed handle 0xFFFFC001 until the queue drains."""
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        files = []
        while True:
            v = self.shooting_file_info()
            if not (v & 0x8000):
                break
            rc, ib = self.op(0x1008, [0xFFFFC001])
            name, size = '', None
            if len(ib) >= 52:
                size = struct.unpack_from('<I', ib, 8)[0]
                n = ib[52]
                name = ib[53:53 + n * 2].decode('utf-16-le', 'replace')
            name = name.split('\x00')[0] or 'obj_%d.bin' % len(files)
            rc, data = self.op(0x1009, [0xFFFFC001])
            if data:
                p = out / name
                p.write_bytes(data)
                files.append((p, len(data), size))
            if len(files) > 20:
                break
            time.sleep(0.5)
        return files

    def drain_stale(self, out_dir=None):
        """Empty the camera transfer buffer before shooting (a full buffer blocks new shots)."""
        n = 0
        while True:
            v = self.shooting_file_info()
            if not (v & 0x8000):
                return n
            rc, ib = self.op(0x1008, [0xFFFFC001])
            rc, data = self.op(0x1009, [0xFFFFC001])
            if data and out_dir:
                name = 'stale_%d.bin' % n
                if len(ib) >= 52:
                    k = ib[52]
                    name = (ib[53:53 + k * 2].decode('utf-16-le', 'replace').split('\x00')[0] or name)
                Path(out_dir).mkdir(parents=True, exist_ok=True)
                (Path(out_dir) / name).write_bytes(data)
            n += 1
            if n > 20:
                return n
            time.sleep(0.4)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--symmetric', type=int, metavar='K', default=0,
                    help='recommended: K steps per side around the AF point -> 2K+1 photos')
    ap.add_argument('--step', type=int, default=4, help='2 min effective, 3 ultra-fine, 4-6 normal (6 max safe; 7 nonlinear)')
    ap.add_argument('--settle', type=float, default=2.5, help='seconds per card write (RAW: 3.5)')
    ap.add_argument('--interval', type=float, default=0.0, help='extra seconds per frame (flash recharge)')
    ap.add_argument('--no-center', action='store_true', help='skip the shot at the AF point (0)')
    ap.add_argument('--no-af', action='store_true', help='pure MF: do not AF-lock first')
    ap.add_argument('--keep-mf', action='store_true', help='leave the camera in MF afterwards')
    ap.add_argument('--dry-run', action='store_true', help='same moves, no shutter (peaking preview)')
    ap.add_argument('--download', metavar='DIR', default=None, help='after each shot, wait for 0xD215 0x8000 and pull files (GetObject 0xFFFFC001) into DIR')
    # legacy monotonic mode
    ap.add_argument('--frames', type=int, default=5)
    ap.add_argument('--near', type=int, default=0)
    ap.add_argument('--rewind', action='store_true')
    a = ap.parse_args()
    if a.step == 1:
        raise SystemExit('step 1 is ignored by the camera; use 2..6')
    if a.step not in (2, 3, 4, 5, 6):
        print('warning: step %d is outside the verified 2..6 range' % a.step)

    cam = UsbPtp()
    cam.connect()
    stale = cam.drain_stale(a.download)
    if stale:
        print('drained %d stale queued file(s)' % stale)
    if not a.no_af:
        cam.mf(False)          # leave MF so AF can run
        time.sleep(0.6)
        cam.af_half()
        time.sleep(0.5)
        print('AF locked at 0')
    if not cam.mf(True):
        raise SystemExit('MF on failed')
    print('MF frozen')

    def shot(pos):
        if not a.dry_run:
            if not cam.capture():
                raise SystemExit('capture at %+d rejected' % pos)
            if a.download:
                cam.wait_ready(90)
                for p, got, want in cam.download_all(a.download):
                    print('  saved %s %d bytes%s' % (p, got, '' if want in (None, got) else ' (info says %d)' % want), flush=True)
            else:
                time.sleep(a.settle + a.interval)
        print('shot at %+d %s' % (pos, '(dry)' if a.dry_run else ''), flush=True)

    def move(delta):
        if not cam.step(delta):
            raise SystemExit('step rejected')
        time.sleep(0.3)

    if a.symmetric:
        k = a.symmetric
        pos = 0
        if not a.no_center:
            shot(0)
        for _ in range(k):
            move(-a.step); pos -= a.step; shot(pos)
        for _ in range(k):
            move(a.step); pos += a.step
        for _ in range(k):
            move(a.step); pos += a.step; shot(pos)
        for _ in range(k):
            move(-a.step); pos -= a.step
        print('back at %+d' % pos)
    else:
        frames = a.frames if a.near == 0 else max(a.frames, 2 * a.near + 1)
        pos = 0
        if a.near:
            for _ in range(a.near):
                move(-a.step); pos -= a.step
            print('backed off to %+d' % pos)
        for i in range(frames):
            shot(pos)
            if i + 1 < frames:
                move(a.step); pos += a.step
        if a.rewind and pos:
            for _ in range(abs(pos) // a.step):
                move(-a.step if pos > 0 else a.step)
            print('rewound to start')
    if not a.keep_mf:
        cam.mf(False)
        print('MF released (camera returns to its own mode)')
    print('BRACKET DONE')


if __name__ == '__main__':
    main()
