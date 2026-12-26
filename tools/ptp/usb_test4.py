"""Fresh-session sequence: Open->GetDeviceInfo->SDIO->MF(0xD2D2)->FocusMode(0x1016)->steps."""
import struct
import time

import usb.core
import usb.backend.libusb1 as libusb1

be = libusb1.get_backend(find_library=lambda _: 'C:/tools/libusb/libusb-1.0.dll')
d = usb.core.find(idVendor=0x054C, idProduct=0x0C33, backend=be)
try:
    d.set_configuration()
except usb.core.USBError:
    pass
usb.util.claim_interface(d, 0)
tid = 0


def op(code, params=(), payload=None):
    global tid
    tid += 1
    pb = b''.join(struct.pack('<I', p) for p in params)
    d.write(0x02, struct.pack('<IHHI', 12 + len(pb), 1, code, tid) + pb, 2000)
    if payload is not None:
        d.write(0x02, struct.pack('<IHHI', 12 + len(payload), 2, 0, tid) + payload, 2000)
    data = b''
    while True:
        h = bytes(d.read(0x81, 12, 5000))
        ln, t, rc, _ = struct.unpack('<IHHI', h)
        body = bytes(d.read(0x81, ln - 12, 5000)) if ln > 12 else b''
        if t == 2:
            data += body
        elif t == 3:
            return rc, data


def try_op(label, code, params=(), payload=None):
    try:
        rc, data = op(code, params, payload)
        print('%-28s rc=0x%04x len=%d' % (label, rc, len(data)))
        return rc, data
    except Exception as e:
        print('%-28s ERR %s' % (label, e))
        for ep in (0x02, 0x81):
            try:
                d.clear_halt(ep)
            except Exception:
                pass
        return None, None


try_op('OpenSession', 0x1002, [1])
try_op('GetDeviceInfo', 0x1001)
for c, p in ((0x9201, [1, 0, 0]), (0x9201, [2, 0, 0]), (0x9202, [0x12C, 0, 0]), (0x9201, [3, 0, 0])):
    try_op('SDIO', c, p)
try_op('MF 0xD2D2 {2,0}', 0x9207, [0xD2D2], bytes([2, 0]))
try_op('FocusMode 0x1016 =1', 0x1016, [0x500A], struct.pack('<H', 1))
print('STEP +3')
try_op('step +3', 0x9207, [0xD2D1], struct.pack('<h', 3))
time.sleep(1.0)
print('STEP -3')
try_op('step -3', 0x9207, [0xD2D1], struct.pack('<h', -3))
