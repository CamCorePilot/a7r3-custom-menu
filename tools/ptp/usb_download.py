"""PTP download test: list storage/objects, fetch the newest object, verify and save.

  python tools/ptp/usb_download.py [--latest N] [--out DIR]
"""
import argparse
import struct
import time
from pathlib import Path

import usb.core
import usb.backend.libusb1 as libusb1

be = libusb1.get_backend(find_library=lambda _: 'C:/tools/libusb/libusb-1.0.dll')


class Cam:
    def __init__(self):
        self.d = usb.core.find(idVendor=0x054C, idProduct=0x0C33, backend=be)
        if self.d is None:
            raise SystemExit('camera not found')
        try:
            self.d.set_configuration()
        except usb.core.USBError:
            pass
        usb.util.claim_interface(self.d, 0)
        for ep in (0x02, 0x81):
            try:
                self.d.clear_halt(ep)
            except Exception:
                pass
        self.tid = 0

    def _write(self, buf):
        off = 0
        while off < len(buf):
            n = self.d.write(0x02, buf[off:], 2000)
            if n <= 0:
                raise SystemExit('bulk OUT failed')
            off += n

    def _read_exact(self, n, timeout=5000):
        b = bytearray()
        while len(b) < n:
            chunk = self.d.read(0x81, min(n - len(b), 1 << 20), timeout)
            if not len(chunk):
                raise SystemExit('bulk IN timeout')
            b += chunk
        return bytes(b)

    def op(self, code, params=(), payload=None, big=False):
        self.tid += 1
        tid = self.tid
        pb = b''.join(struct.pack('<I', p) for p in params)
        self._write(struct.pack('<IHHI', 12 + len(pb), 1, code, tid) + pb)
        if payload is not None:
            self._write(struct.pack('<IHHI', 12 + len(payload), 2, 0, tid) + payload)
        data = bytearray()
        while True:
            h = self._read_exact(12)
            ln, t, rc, _ = struct.unpack('<IHHI', h)
            body = self._read_exact(ln - 12, 20000) if ln > 12 else b''
            if t == 2:
                data += body
            elif t == 3:
                return rc, bytes(data)

    def connect(self):
        rc, _ = self.op(0x1002, [1])
        if rc not in (0x2001, 0x201E):
            raise SystemExit('OpenSession 0x%04x' % rc)
        self.op(0x1001)
        for c, p in ((0x9201, [1, 0, 0]), (0x9201, [2, 0, 0]), (0x9202, [0x12C, 0, 0]), (0x9201, [3, 0, 0])):
            rc, _ = self.op(c, p)
            if rc != 0x2001:
                raise SystemExit('SDIO 0x%04x -> 0x%04x' % (c, rc))


def parse_u32_array(b):
    if len(b) < 4:
        return []
    n = struct.unpack_from('<I', b, 0)[0]
    return list(struct.unpack_from('<%dI' % n, b, 4)) if n and len(b) >= 4 + 4 * n else []


def parse_object_info(b):
    if len(b) < 52:
        return None
    (storage, fmt, prot, csize, tfmt, tsize, tw, th, iw, ih, depth, parent,
     assoc, assocdesc, seq) = struct.unpack_from('<IHHIHHIIIIIIHII', b, 0)
    p = 52
    strings = []
    for _ in range(3):
        ln = b[p]
        strings.append(b[p + 1:p + 1 + ln * 2].decode('utf-16-le', 'replace'))
        p += 1 + ln * 2
    return {'storage': storage, 'format': fmt, 'size': csize, 'name': strings[0],
            'date': strings[1], 'width': iw, 'height': ih}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--latest', type=int, default=1, help='how many newest objects to fetch')
    ap.add_argument('--out', default='dumps/ptp_dl')
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    c = Cam()
    c.connect()
    rc, b = c.op(0x1004)  # GetStorageIDs
    storages = parse_u32_array(b)
    print('storages:', [hex(s) for s in storages])
    handles = []
    for s in storages or [0xFFFFFFFF]:
        rc, b = c.op(0x1007, [s, 0, 0xFFFFFFFF])  # GetObjectHandles
        h = parse_u32_array(b)
        print('storage %#x: %d objects' % (s, len(h)))
        handles += h
    if not handles:
        raise SystemExit('no objects on the card')
    for h in handles[-a.latest:]:
        rc, b = c.op(0x1008, [h])
        info = parse_object_info(b)
        print('handle %#x info:' % h, info)
        if not info:
            continue
        t0 = time.time()
        rc, data = c.op(0x1009, [h])  # GetObject
        dt = time.time() - t0
        name = info['name'] or ('obj_%08x.bin' % h)
        p = out / name
        p.write_bytes(data)
        head = data[:4].hex()
        tail = data[-2:].hex()
        print('saved %s  rc=0x%04x  bytes=%d (info says %d)  %.1fs  head=%s tail=%s' % (
            p, rc, len(data), info['size'], dt, head, tail))


if __name__ == '__main__':
    main()
