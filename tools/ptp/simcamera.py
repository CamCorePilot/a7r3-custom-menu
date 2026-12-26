"""Minimal fake Sony PTP/IP camera over localhost TCP, for offline client tests.

Implements just enough: init handshake, OpenSession, SDIO substeps, SetControlDeviceB
(focus step / capture), SetDevicePropValue(FocusMode), GetDevicePropValue(ObjectInMemory),
and an ObjectAdded event after each capture. Records what the client did.
"""
import queue
import socket
import struct
import threading

from ptpip import (T_INITCMDREQ, T_INITCMDACK, T_INITEVENTREQ, T_INITEVENTACK, T_OPERREQ,
                   T_OPERRESP, T_EVENT, T_STARTDATA, T_DATA, T_ENDDATA,
                   OP_OPENSESSION, OP_GETDEVPROPVALUE, OP_SETDEVPROPVALUE, OP_SDIOCONNECT,
                   OP_SDIOGETEXTDEVINFO, OP_SETCONTROLDEVICEB, PROP_FOCUSMODE,
                   PROP_MANUALFOCUSSTEP, PROP_CAPTURE, PROP_OBJECTINMEMORY,
                   PROP_MANUALFOCUSDIST,
                   EV_OBJECTADDED, RESP_OK, hdr, utf16_name)


def _exact(s, n):
    b = b''
    while len(b) < n:
        c = s.recv(n - len(b))
        if not c:
            raise ConnectionError('closed')
        b += c
    return b


def _read(s):
    length, t = struct.unpack('<II', _exact(s, 8))
    return t, (_exact(s, length - 8) if length > 8 else b'')


class SimCamera:
    def __init__(self, save_delay=0.05):
        self.steps = []
        self.captures = 0
        self.focus_mode = None
        self.focus_dist = 20
        self.saving = 0
        self.save_delay = save_delay
        self.port = None
        self._eq = queue.Queue()
        self._srv = None
        self._stop = False

    def start(self):
        self._srv = socket.socket()
        self._srv.bind(('127.0.0.1', 0))
        self._srv.listen(2)
        self.port = self._srv.getsockname()[1]
        threading.Thread(target=self._run, daemon=True).start()
        return self.port

    def stop(self):
        self._stop = True
        if self._srv:
            try:
                self._srv.close()
            except OSError:
                pass

    def _run(self):
        main, _ = self._srv.accept()
        t, b = _read(main)
        if t != T_INITCMDREQ:
            return
        body = struct.pack('<I', 1) + b'\x11' * 16 + utf16_name('ILCE-7RM3-SIM')
        main.sendall(hdr(8 + len(body), T_INITCMDACK) + body)
        evt, _ = self._srv.accept()
        threading.Thread(target=self._event_loop, args=(evt,), daemon=True).start()
        try:
            self._main_loop(main)
        except (ConnectionError, OSError):
            pass
        finally:
            for s in (main, evt):
                try:
                    s.close()
                except OSError:
                    pass

    def _event_loop(self, evt):
        t, b = _read(evt)
        if t != T_INITEVENTREQ:
            return
        conn = struct.unpack('<I', b[:4])[0]
        evt.sendall(hdr(12, T_INITEVENTACK) + struct.pack('<I', conn))
        while not self._stop:
            try:
                code, params = self._eq.get(timeout=0.2)
            except queue.Empty:
                continue
            body = struct.pack('<H', code) + b''.join(struct.pack('<I', p) for p in params)
            try:
                evt.sendall(hdr(8 + len(body), T_EVENT) + body)
            except OSError:
                return

    def _resp(self, main, tid, code=RESP_OK, data=None):
        if data is not None:
            main.sendall(hdr(20, T_STARTDATA) + struct.pack('<III', tid, len(data), 0))
            main.sendall(hdr(12 + len(data), T_DATA) + struct.pack('<I', tid) + data)
            main.sendall(hdr(12, T_ENDDATA) + struct.pack('<I', tid))
        main.sendall(hdr(10, T_OPERRESP) + struct.pack('<H', code))

    def _main_loop(self, main):
        while not self._stop:
            t, b = _read(main)
            if t != T_OPERREQ:
                continue
            phase, opcode, tid = struct.unpack('<IHI', b[:10])
            params = [struct.unpack('<I', b[i:i + 4])[0] for i in range(10, len(b) - 3, 4)]
            payload = b''
            if phase:
                _read(main)  # STARTDATA
                dt, db = _read(main)
                payload = db[4:]
                _read(main)  # ENDDATA
            self._dispatch(main, opcode, tid, params, payload)

    def _dispatch(self, main, opcode, tid, params, payload):
        if opcode in (OP_OPENSESSION, OP_SDIOCONNECT, OP_SDIOGETEXTDEVINFO):
            self._resp(main, tid)
        elif opcode == OP_SETDEVPROPVALUE and params and params[0] == PROP_FOCUSMODE:
            self.focus_mode = struct.unpack('<H', payload[:2])[0]
            self._resp(main, tid)
        elif opcode == OP_SETCONTROLDEVICEB and params:
            prop = params[0]
            if prop == PROP_MANUALFOCUSSTEP:
                d = struct.unpack('<h', payload[:2])[0]
                self.steps.append(d)
                self.focus_dist = max(0, min(100, self.focus_dist + d))
                self._resp(main, tid)
            elif prop == PROP_CAPTURE:
                if payload and payload[0] == 2:
                    self.captures += 1
                    self.saving = 1
                    threading.Timer(self.save_delay, self._saved).start()
                self._resp(main, tid)
            else:
                self._resp(main, tid)
        elif opcode == OP_GETDEVPROPVALUE and params and params[0] == PROP_OBJECTINMEMORY:
            self._resp(main, tid, data=struct.pack('<I', self.saving))
        elif opcode == OP_GETDEVPROPVALUE and params and params[0] == PROP_MANUALFOCUSDIST:
            self._resp(main, tid, data=struct.pack('<I', self.focus_dist))
        else:
            self._resp(main, tid, code=0x2005)  # operation not supported

    def _saved(self):
        self.saving = 0
        self._eq.put((EV_OBJECTADDED, [0x00010001]))
