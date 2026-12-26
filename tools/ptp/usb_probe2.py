"""Controlled PTP-over-USB bring-up probe: one variable per stage, fresh open each time."""
import struct
import threading
import time

import usb.core
import usb.backend.libusb1 as libusb1

DLL = 'C:/tools/libusb/libusb-1.0.dll'
VID, PID = 0x054C, 0x0C33
be = libusb1.get_backend(find_library=lambda _: DLL)


def fresh():
    d = usb.core.find(idVendor=VID, idProduct=PID, backend=be)
    if d is None:
        raise SystemExit('device not found (driver? PC Remote?)')
    try:
        d.set_configuration()
    except usb.core.USBError:
        pass
    return d


def cmd_container(code, tid, params=b''):
    body = struct.pack('<I', 1)[:0] + b''.join(struct.pack('<I', p) for p in params) if isinstance(params, (list, tuple)) else params
    return struct.pack('<IHHI', 12 + len(body), 1, code, tid) + body


def try_opensession(label, setup=None, pump=False, tid=1):
    d = fresh()
    try:
        usb.util.claim_interface(d, 0)
        try:
            d.detach_kernel_driver(0)
        except Exception:
            pass
        if setup:
            setup(d)
        stop = False
        if pump:
            def ev():
                while not stop:
                    try:
                        d.read(0x83, 32, 200)
                    except Exception:
                        pass
            threading.Thread(target=ev, daemon=True).start()
            time.sleep(0.3)
        try:
            n = d.write(0x02, cmd_container(0x1002, tid, [1]), 1500)
            r = d.read(0x81, 512, 3000)
            print(label, 'OK write', n, 'resp', bytes(r).hex())
        except Exception as e:
            print(label, 'FAIL', e)
        stop = True
    finally:
        try:
            usb.util.release_interface(d, 0)
        except Exception:
            pass
        try:
            usb.util.dispose_resources(d)
        except Exception:
            pass


def alt0(d):
    try:
        d.set_interface_altsetting(interface=0, alternate_setting=0)
        print('  alt setting 0 set')
    except Exception as e:
        print('  alt set fail', e)


def reset67(d):
    try:
        d.ctrl_transfer(0x21, 0x67, 0, 0, None, 1000)
        time.sleep(0.3)
        print('  reset 0x67 sent')
    except Exception as e:
        print('  reset fail', e)


print('--- stage A: plain, no reset, tid=1 (fresh enumeration) ---')
try_opensession('A')
print('--- stage B: alt-setting 0 + detach ---')
try_opensession('B', setup=alt0)
print('--- stage C: device reset 0x67 ---')
try_opensession('C', setup=reset67)
print('--- stage D: event endpoint pump ---')
try_opensession('D', pump=True)
print('--- stage E: tid=0 ---')
try_opensession('E', tid=0)
