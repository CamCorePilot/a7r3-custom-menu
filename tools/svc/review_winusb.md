# Review of inputs/winusb_backend.py

Concrete issues found by reading the file (no execution possible):

- L69 / L91: `Endpoint(p.PipeId, p.PipeType, ...)` maps PipeId -> bEndpointAddress and PipeType -> bmAttributes. GenericUsbDriver (ref_generic_driver.py L17-20) filters on `ep.bmAttributes == USB_ENDPOINT_TYPE_BULK(2)` and `ep.bEndpointAddress & 0x80 == direction`, i.e. it expects a real endpoint address with the IN/OUT bit. PipeId is not documented as carrying that bit; if it does not, no endpoints match -> "No in endpoint found" (ref_generic_driver.py L11). Unverified against winusb headers.
- L65 / L68: WinUsb_QueryInterfaceSettings and WinUsb_QueryPipe return values are never checked. On failure bNumEndpoints stays 0 -> empty eps -> GenericUsbDriver raises a confusing "No in endpoint found", and the backend handle is leaked (no close on this path).
- L84: `wu.WinUsb_SetPipePolicy(self.h, ep, self.PIPE_TRANSFER_TIMEOUT, 4, ...)` passes policy type = 3 as WINUSB_PIPE_POLICY... unverified against winusb headers; if the enum value is wrong the timeout silently does nothing (return unchecked).
- L95 / L104 / L112: on failure they raise GenericUsbException() with no message and discard the Win32 error code, making failures hard to diagnose.
- L59: CreateFileW access mask 0xC0000000 / share mode 3 / flags 0x40000080 are unverified against what pmca expects (GENERIC_READ|WRITE? FILE_SHARE_RW?); also `self.dev in (None, INVALID)` relies on CreateFileW returning -1 as int with use_last_error — plausible but untested here.
- L110: Setup RequestType = 0x43 hardcoded "as in the libusb backend"; not verified against pmca's expected vendor request type (OUT|vendor|recipient other). If wrong, start/stop requests fail silently (start() swallows GenericUsbException at ref_sony_senser.py L82-84).
- L116: open_camera default path hardcodes instance id `6&28cedd2c&0&7` — machine-specific and stale after re-enumeration; should come from the registry (see senser_session.device_path).
- L91: `next(...)` raises StopIteration if no endpoint matches ep -> unhandled crash instead of a clean error.
- L87/L102/L108: repeated `from pmca.usb.driver.generic import GenericUsbException` inside hot paths (minor perf, not correctness).
