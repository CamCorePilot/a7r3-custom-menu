"""WinUSB (ctypes) backend for the Python senser classes of Sony-PMCA-RE (pmca.usb.sony), so the camera in service mode
(USB 0x054c:0x0336, already bound to WinUSB by pmca-console) can be driven from scripts.
Provides what GenericUsbDriver expects of a backend: getId, getEndpoints, reset, read, write, vendorRequestOut.
Reads always use a buffer that is a multiple of the endpoint's max packet size (USB3: 1024) and keep any surplus for the next read."""
import ctypes, os, sys, collections
from ctypes import wintypes as wt

PMCA = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "tools", "Sony-PMCA-RE")
if PMCA not in sys.path: sys.path.insert(0, PMCA)

from pmca.usb.driver.generic import GenericUsbException  # noqa: E402  (needs the PMCA path above)

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
wu = ctypes.WinDLL("winusb", use_last_error=True)
k32.CreateFileW.restype = wt.HANDLE
k32.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, ctypes.c_void_p, wt.DWORD, wt.DWORD, wt.HANDLE]
k32.CloseHandle.argtypes = [wt.HANDLE]
INVALID = wt.HANDLE(-1).value


class IfDesc(ctypes.Structure):
    _pack_ = 1
    _fields_ = [(n, ctypes.c_ubyte) for n in ("bLength", "bDescriptorType", "bInterfaceNumber", "bAlternateSetting", "bNumEndpoints",
                                             "bInterfaceClass", "bInterfaceSubClass", "bInterfaceProtocol", "iInterface")]


class PipeInfo(ctypes.Structure):
    _fields_ = [("PipeType", ctypes.c_int), ("PipeId", ctypes.c_ubyte), ("MaximumPacketSize", ctypes.c_ushort), ("Interval", ctypes.c_ubyte)]


class Setup(ctypes.Structure):
    _pack_ = 1
    _fields_ = [("RequestType", ctypes.c_ubyte), ("Request", ctypes.c_ubyte), ("Value", ctypes.c_ushort), ("Index", ctypes.c_ushort), ("Length", ctypes.c_ushort)]


for fn, args in {
    "WinUsb_Initialize": [wt.HANDLE, ctypes.POINTER(wt.HANDLE)],
    "WinUsb_Free": [wt.HANDLE],
    "WinUsb_QueryInterfaceSettings": [wt.HANDLE, ctypes.c_ubyte, ctypes.POINTER(IfDesc)],
    "WinUsb_QueryPipe": [wt.HANDLE, ctypes.c_ubyte, ctypes.c_ubyte, ctypes.POINTER(PipeInfo)],
    "WinUsb_SetPipePolicy": [wt.HANDLE, ctypes.c_ubyte, wt.ULONG, wt.ULONG, ctypes.c_void_p],
    "WinUsb_ReadPipe": [wt.HANDLE, ctypes.c_ubyte, ctypes.c_void_p, wt.ULONG, ctypes.POINTER(wt.ULONG), ctypes.c_void_p],
    "WinUsb_WritePipe": [wt.HANDLE, ctypes.c_ubyte, ctypes.c_void_p, wt.ULONG, ctypes.POINTER(wt.ULONG), ctypes.c_void_p],
    "WinUsb_ControlTransfer": [wt.HANDLE, Setup, ctypes.c_void_p, wt.ULONG, ctypes.POINTER(wt.ULONG), ctypes.c_void_p],
    "WinUsb_ResetPipe": [wt.HANDLE, ctypes.c_ubyte],
}.items():
    f = getattr(wu, fn); f.argtypes = args; f.restype = wt.BOOL

Endpoint = collections.namedtuple("Endpoint", "bEndpointAddress bmAttributes wMaxPacketSize")


def win_error(what):
    return OSError("%s failed, Win32 error %d" % (what, ctypes.get_last_error()))


class WinUsbBackend(object):
    AUTO_CLEAR_STALL = 2
    PIPE_TRANSFER_TIMEOUT = 3

    def __init__(self, path, vid=0x054c, pid=0x0336):
        self.ids = (vid, pid)
        self.dev = k32.CreateFileW(path, 0xC0000000, 3, None, 3, 0x40000080, None)  # RW, share RW, OPEN_EXISTING, OVERLAPPED|NORMAL
        if self.dev in (None, INVALID): raise win_error("CreateFile")
        self.h = wt.HANDLE()
        if not wu.WinUsb_Initialize(self.dev, ctypes.byref(self.h)):
            e = ctypes.get_last_error(); k32.CloseHandle(self.dev)
            raise OSError("WinUsb_Initialize failed, Win32 error %d" % e)
        d = IfDesc()
        self.eps = []
        try:
            if not wu.WinUsb_QueryInterfaceSettings(self.h, 0, ctypes.byref(d)): raise win_error("WinUsb_QueryInterfaceSettings")
            for i in range(d.bNumEndpoints):
                p = PipeInfo()
                if not wu.WinUsb_QueryPipe(self.h, 0, i, ctypes.byref(p)): raise win_error("WinUsb_QueryPipe")
                self.eps.append(Endpoint(p.PipeId, p.PipeType, p.MaximumPacketSize))  # PipeId is the endpoint address incl. the direction bit
        except OSError:
            self.close(); raise
        self.pending = {}      # endpoint -> surplus bytes from a previous read
        self.timeouts = {}

    def close(self):
        wu.WinUsb_Free(self.h); k32.CloseHandle(self.dev)

    # ---- what GenericUsbDriver needs ----
    def getId(self): return self.ids
    def getEndpoints(self): return self.eps
    def reset(self):
        self.pending.clear()

    def _timeout(self, ep, ms):
        ms = 0 if ms is None else int(ms)  # 0 = wait forever
        if self.timeouts.get(ep) != ms:
            v = wt.ULONG(ms); wu.WinUsb_SetPipePolicy(self.h, ep, self.PIPE_TRANSFER_TIMEOUT, 4, ctypes.byref(v)); self.timeouts[ep] = ms

    def read(self, ep, length, timeout=None):
        left = self.pending.get(ep, b"")
        if left:
            self.pending[ep] = left[length:]; return left[:length]
        mps = next((e.wMaxPacketSize for e in self.eps if e.bEndpointAddress == ep), 0)
        if not mps: raise GenericUsbException("no such endpoint %#x" % ep)
        size = max(mps, -(-length // mps) * mps)
        buf = ctypes.create_string_buffer(size); n = wt.ULONG(0)
        # pmca's sendSenserPacket reads 0x200 bytes after every chunk that is a multiple of 512 to swallow a zero-length packet;
        # on USB3 (1024-byte packets) an odd multiple of 512 ends with a short packet and no such packet follows, so that probe must not stall
        probe = length == 0x200 and timeout is None
        self._timeout(ep, 300 if probe else 5000 if timeout is None else timeout)
        if not wu.WinUsb_ReadPipe(self.h, ep, buf, size, ctypes.byref(n), None):
            err = ctypes.get_last_error()
            if probe and err == 121: return b""  # ERROR_SEM_TIMEOUT
            raise GenericUsbException("WinUsb_ReadPipe ep %#x: Win32 error %d" % (ep, err))
        data = buf.raw[:n.value]
        self.pending[ep] = data[length:]
        return data[:length]

    def write(self, ep, data):
        n = wt.ULONG(0); self._timeout(ep, 5000)
        if not wu.WinUsb_WritePipe(self.h, ep, bytes(data), len(data), ctypes.byref(n), None):
            raise GenericUsbException("WinUsb_WritePipe ep %#x: Win32 error %d" % (ep, ctypes.get_last_error()))

    def vendorRequestOut(self, request, value, index, data=b""):
        n = wt.ULONG(0)
        s = Setup(0x43, request, value, index, len(data))  # OUT | vendor | recipient other (as in the libusb backend)
        buf = ctypes.create_string_buffer(bytes(data), max(1, len(data)))
        if not wu.WinUsb_ControlTransfer(self.h, s, buf, len(data), ctypes.byref(n), None):
            raise GenericUsbException("WinUsb_ControlTransfer: Win32 error %d" % ctypes.get_last_error())


def open_camera(path=r"\\?\USB#VID_054C&PID_0336#6&28cedd2c&0&7#{a5dcbf10-6530-11d2-901f-00c04fb951ed}"):
    """Return (backend, GenericUsbDriver). VID/PID are taken from the path (getId() decides the auth variant, so they must be right)."""
    import re
    from pmca.usb.driver.generic import GenericUsbDriver
    m = re.search(r"VID_([0-9A-Fa-f]{4})&PID_([0-9A-Fa-f]{4})", path)
    b = WinUsbBackend(path, int(m.group(1), 16), int(m.group(2), 16))
    return b, GenericUsbDriver(b)
