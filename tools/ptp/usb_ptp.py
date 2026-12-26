"""PC-side PTP-over-USB control client (camera in PC Remote; WinUSB/libusbK driver via Zadig).

  python tools/ptp/usb_ptp.py --step 3          # one focus step, read distance before/after
  python tools/ptp/usb_ptp.py --bracket 5 --step 3

Container framing per prism-research PtpContainer (12-byte LE header). Control-only.
"""
import argparse
import struct
import sys
import time
from pathlib import Path

import usb.core
import usb.backend.libusb1 as libusb1

DLL = Path('C:/tools/libusb/libusb-1.0.dll')
VID, PID = 0x054C, 0x0C33
T_CMD, T_DATA, T_RESP = 1, 2, 3
OP_OPENSESSION, OP_GETPROP, OP_SETPROP, OP_SETCTRLB = 0x1002, 0x1015, 0x1016, 0x9207
OP_SDIOCONNECT, OP_SDIOEXTINFO = 0x9201, 0x9202
PROP_FOCUSMODE, PROP_STEP, PROP_DIST, PROP_CAPTURE, PROP_OBJMEM = 0x500A, 0xD2D1, 0xD24C, 0xD2C2, 0xD215
OK = 0x2001


class UsbPtp:
    def __init__(self):
        be = libusb1.get_backend(find_library=lambda _: str(DLL))
        self.dev = usb.core.find(idVendor=VID, idProduct=PID, backend=be)
        if self.dev is None:
            raise SystemExit('no Sony PC-Remote device (set PC Remote + WinUSB driver)')
        try:
            self.dev.set_configuration()
        except usb.core.USBError:
            pass
        self.iface = 0
        usb.util.claim_interface(self.dev, self.iface)
        self.ep_out, self.ep_in = 0x02, 0x81
        self.tid = 0
        time.sleep(0.5)
        self.class_reset()

    def class_reset(self):
        try:
            self.dev.ctrl_transfer(0x21, 0x66, 0, 0, None, 1000)
        except usb.core.USBError:
            pass
        time.sleep(0.3)

    def _write(self, buf):
        off = 0
        while off < len(buf):
            n = self.dev.write(self.ep_out, buf[off:], 2000)
            if n <= 0:
                raise SystemExit('bulk OUT failed')
            off += n

    def _read(self, n):
        b = bytes()
        while len(b) < n:
            chunk = self.dev.read(self.ep_in, n - len(b), 5000)
            if not len(chunk):
                raise SystemExit('bulk IN timeout')
            b += bytes(chunk)
        return b

    def _container(self, t, code, tid, payload):
        return struct.pack('<IHHI', 12 + len(payload), t, code, tid) + payload

    def op(self, opcode, params=(), payload=None):
        self.tid += 1
        tid = self.tid
        pb = b''.join(struct.pack('<I', p) for p in params)
        self._write(self._container(T_CMD, opcode, tid, pb))
        if payload is not None:
            self._write(self._container(T_DATA, 0, tid, payload))
        data = b''
        while True:
            h = self._read(12)
            ln, t, code, _tid = struct.unpack('<IHHI', h)
            body = self._read(ln - 12) if ln > 12 else b''
            if t == T_DATA:
                data += body
            elif t == T_RESP:
                return code, data

    def connect(self):
        rc, _ = self.op(OP_OPENSESSION, [1])
        if rc != OK:
            self.class_reset()
            rc, _ = self.op(OP_OPENSESSION, [1])
        if rc != OK:
            raise SystemExit('OpenSession failed 0x%04x' % rc)
        for o, p in ((OP_SDIOCONNECT, [1, 0, 0]), (OP_SDIOCONNECT, [2, 0, 0]),
                     (OP_SDIOEXTINFO, [0x12C, 0, 0]), (OP_SDIOCONNECT, [3, 0, 0]),
                     (OP_SDIOEXTINFO, [0x12C, 0, 0])):
            rc, _ = self.op(o, p)
            if rc != OK:
                raise SystemExit('SDIO init 0x%04x failed 0x%04x' % (o, rc))
        return 'usb- pt p session open'

    def focus_distance(self):
        rc, d = self.op(OP_GETPROP, [PROP_DIST])
        return struct.unpack('<I', d[:4])[0] if rc == OK and len(d) >= 4 else None

    def set_mf(self, mf=True):
        rc, _ = self.op(OP_SETPROP, [PROP_FOCUSMODE], struct.pack('<H', 4 if mf else 1))
        return rc == OK

    def step(self, s):
        rc, _ = self.op(OP_SETCTRLB, [PROP_STEP], struct.pack('<h', s))
        return rc == OK

    def capture(self):
        rc, _ = self.op(OP_SETCTRLB, [PROP_CAPTURE], bytes([2, 0]))
        return rc == OK

    def obj_in_memory(self):
        rc, d = self.op(OP_GETPROP, [PROP_OBJMEM])
        return struct.unpack('<I', d[:4])[0] if rc == OK and len(d) >= 4 else None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--step', type=int, default=3)
    ap.add_argument('--bracket', type=int, default=0)
    a = ap.parse_args()
    c = UsbPtp()
    print('connect:', c.connect())
    print('mf:', c.set_mf(True))
    d0 = c.focus_distance()
    print('distance before:', d0)
    if a.bracket:
        for i in range(a.bracket):
            print('capture', i, c.capture())
            end = time.time() + 15
            while time.time() < end and (c.obj_in_memory() or 0):
                time.sleep(0.2)
            if i + 1 < a.bracket:
                print('step', c.step(a.step))
            print('distance:', c.focus_distance())
        print('BRACKET DONE')
    else:
        print('step:', c.step(a.step))
        time.sleep(0.5)
        print('distance after:', c.focus_distance())


if __name__ == '__main__':
    main()
