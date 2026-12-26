"""USB2 PTP: OpenSession->SDIO->MF->focus step (+3 then -3), no property reads."""
import struct
import time

import usb.core
import usb.backend.libusb1 as libusb1

be = libusb1.get_backend(find_library=lambda _: 'C:/tools/libusb/libusb-1.0.dll')
d = usb.core.find(idVendor=0x054C, idProduct=0x0C33, backend=be)
if d is None:
    raise SystemExit('device not found')
try:
    d.reset()
    time.sleep(2.0)
except Exception as e:
    print('reset:', e)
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


print('OpenSession:', hex(op(0x1002, [1])[0]))
for code, p in ((0x9201, [1, 0, 0]), (0x9201, [2, 0, 0]), (0x9202, [0x12C, 0, 0]), (0x9201, [3, 0, 0])):
    print('init 0x%04x ->' % code, hex(op(code, p)[0]))
print('MF:', hex(op(0x9207, [0x500A], bytes([4, 0]))[0]))
print('STEP +3:', hex(op(0x9207, [0xD2D1], struct.pack('<h', 3))[0]))
time.sleep(1.0)
print('STEP +3 again:', hex(op(0x9207, [0xD2D1], struct.pack('<h', 3))[0]))
time.sleep(1.0)
print('STEP -6 back:', hex(op(0x9207, [0xD2D1], struct.pack('<h', -6))[0]))
