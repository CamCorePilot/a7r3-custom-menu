"""Read & parse Sony GetAllDevicePropData (0x9209) blob over USB PTP (format per alpha-fairy decoder).

  python tools/ptp/sony_props.py            # print interesting props once
  python tools/ptp/sony_props.py --watch    # print focus distance every second (turn the ring)
"""
import argparse
import struct
import time

import usb.core
import usb.backend.libusb1 as libusb1

be = libusb1.get_backend(find_library=lambda _: 'C:/tools/libusb/libusb-1.0.dll')
D24C_FOCUS = 0xD24C


def open_dev():
    d = usb.core.find(idVendor=0x054C, idProduct=0x0C33, backend=be)
    if d is None:
        raise SystemExit('camera not found')
    try:
        d.set_configuration()
    except usb.core.USBError:
        pass
    usb.util.claim_interface(d, 0)
    for ep in (0x02, 0x81):
        try:
            d.clear_halt(ep)
        except Exception:
            pass
    return d


def op(d, tid, code, params=(), payload=None):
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


def parse_blob(p):
    """Return dict propcode -> (datatype, value) for simple integer props."""
    out = {}
    if len(p) < 8:
        return out
    total = struct.unpack_from('<i', p, 0)[0]
    i = 8
    seen = 0
    while i + 6 <= len(p) and seen <= total:
        propcode, datatype = struct.unpack_from('<HH', p, i)
        i += 4
        if datatype == 0:
            i += 4
            continue
        if propcode == 0:
            i += 4
            continue
        i += 2  # get/set visibility
        dsz = {1: 1, 2: 1, 3: 2, 4: 2, 5: 4, 6: 4, 7: 8, 8: 8, 9: 16, 0xA: 16}.get(datatype & 0x0F, 1)
        val = None
        if datatype <= 0x0A:
            i += dsz  # default
            raw = p[i:i + dsz]
            i += dsz
            signed = (datatype & 1) == 1
            val = int.from_bytes(raw, 'little', signed=signed)
        elif datatype == 0xFFFF:
            elecnt = p[i]
            i += 1 + elecnt * 2
        elif datatype & 0x4000:
            elecnt = struct.unpack_from('<I', p, i)[0]
            i += 4 + dsz * elecnt
        form = p[i]
        i += 1
        if form == 1:
            i += 3 * dsz
        elif form == 2:
            enumcnt = struct.unpack_from('<H', p, i)[0]
            i += 2 + enumcnt * dsz
        if val is not None:
            out[propcode] = (datatype, val)
        seen += 1
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--watch', action='store_true')
    a = ap.parse_args()
    d = open_dev()
    tid = 2000
    tid += 1
    rc, _ = op(d, tid, 0x1002, [1])
    if rc not in (0x2001, 0x201E):
        raise SystemExit('OpenSession 0x%04x' % rc)
    tid += 1
    op(d, tid, 0x1001)
    for c, p in ((0x9201, [1, 0, 0]), (0x9201, [2, 0, 0]), (0x9202, [0x12C, 0, 0]), (0x9201, [3, 0, 0])):
        tid += 1
        op(d, tid, c, p)
    while True:
        tid += 1
        rc, blob = op(d, tid, 0x9209)
        if rc != 0x2001:
            print('0x9209 rc=0x%04x' % rc)
            break
        props = parse_blob(blob)
        fd = props.get(D24C_FOCUS)
        print('props=%d  focusDist(0xD24C)=%s  focusMode(0x500A)=%s' % (
            len(props), fd[1] if fd else None, props.get(0x500A, (0, None))[1]))
        if not a.watch:
            for pc in (0x500A, 0xD24C, 0xD2D1, 0xD2D2, 0x5005, 0x5007):
                if pc in props:
                    print('  0x%04X dt=%d val=%s' % (pc, props[pc][0], props[pc][1]))
            break
        time.sleep(1.0)


if __name__ == '__main__':
    main()
