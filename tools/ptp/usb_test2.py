"""Clean USB2 PTP test: no class reset, Sony 0x9207 for MF/step, 0x1015 for reads."""
import struct
import time

import usb.core
import usb.backend.libusb1 as libusb1

DLL = 'C:/tools/libusb/libusb-1.0.dll'
be = libusb1.get_backend(find_library=lambda _: DLL)
d = usb.core.find(idVendor=0x054C, idProduct=0x0C33, backend=be)
if d is None:
    raise SystemExit('device not found')
try:
    d.set_configuration()
except usb.core.USBError:
    pass
usb.util.claim_interface(d, 0)
tid = 0


def clear():
    for ep in (0x02, 0x81):
        try:
            d.clear_halt(ep)
        except Exception:
            pass


def op(code, params=(), payload=None, tries=2):
    global tid
    for attempt in range(tries):
        tid += 1
        pb = b''.join(struct.pack('<I', p) for p in params)
        try:
            d.write(0x02, struct.pack('<IHHI', 12 + len(pb), 1, code, tid) + pb, 2000)
            if payload is not None:
                d.write(0x02, struct.pack('<IHHI', 12 + len(payload), 2, 0, tid) + payload, 2000)
            data = b''
            while True:
                h = d.read(0x81, 12, 5000)
                h = bytes(h)
                ln, t, rc, _tid = struct.unpack('<IHHI', h)
                body = bytes(d.read(0x81, ln - 12, 5000)) if ln > 12 else b''
                if t == 2:
                    data += body
                elif t == 3:
                    return rc, data
        except Exception as e:
            print('  op 0x%04x attempt %d err %s' % (code, attempt + 1, e))
            clear()
            time.sleep(0.3)
    raise SystemExit('op 0x%04x failed' % code)


print('OpenSession:', hex(op(0x1002, [1])[0]))
for code, p in ((0x9201, [1, 0, 0]), (0x9201, [2, 0, 0]), (0x9202, [0x12C, 0, 0]), (0x9201, [3, 0, 0])):
    print('init 0x%04x %s ->' % (code, p), hex(op(code, p)[0]))

rc, dta = op(0x9207, [0x500A], bytes([4, 0]))
print('MF via 0x9207 rc=0x%04x' % rc)
rc, dta = op(0x1015, [0xD24C])
print('dist rc=0x%04x' % rc, struct.unpack('<I', dta[:4])[0] if len(dta) >= 4 else dta)
print('STEP +3 ->')
rc, _ = op(0x9207, [0xD2D1], struct.pack('<h', 3))
print('step rc=0x%04x' % rc)
time.sleep(0.6)
rc, dta = op(0x1015, [0xD24C])
print('dist after rc=0x%04x' % rc, struct.unpack('<I', dta[:4])[0] if len(dta) >= 4 else dta)
