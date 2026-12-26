"""PTP/IP client core for Sony Alpha focus bracketing (wire format per alpha-fairy PtpIpCamera).

Two TCP sockets (command + event) to port 15740. Init: CMD_REQ -> CMD_ACK -> EVENT_REQ ->
EVENT_ACK -> OpenSession -> Sony SDIO substeps. Operations carry an optional data phase
(STARTDATA/DATA/ENDDATA). Events (ObjectAdded 0xC201) arrive on the event socket.
"""
import socket
import struct
import uuid

PORT = 15740
T_INITCMDREQ, T_INITCMDACK, T_INITEVENTREQ, T_INITEVENTACK, T_INITFAILED = 1, 2, 3, 4, 5
T_OPERREQ, T_OPERRESP, T_EVENT, T_STARTDATA, T_DATA, T_CANCELDATA, T_ENDDATA = 6, 7, 8, 9, 10, 11, 12

OP_OPENSESSION = 0x1002
OP_GETDEVPROPVALUE = 0x1015
OP_SETDEVPROPVALUE = 0x1016
OP_SDIOCONNECT = 0x9201
OP_SDIOGETEXTDEVINFO = 0x9202
OP_SETCONTROLDEVICEB = 0x9207

PROP_FOCUSMODE = 0x500A
PROP_MANUALFOCUSSTEP = 0xD2D1
PROP_MANUALFOCUSDIST = 0xD24C
PROP_AUTOFOCUS = 0xD2C1
PROP_CAPTURE = 0xD2C2
PROP_OBJECTINMEMORY = 0xD215
EV_OBJECTADDED = 0xC201
EV_PROPERTYCHANGED = 0xC203

RESP_OK = 0x2001


def hdr(length, ptype):
    return struct.pack('<II', length, ptype)


def utf16_name(s, words=256):
    b = s.encode('utf-16-le')[:words * 2]
    return b + b'\x00' * (words * 2 - len(b))


class PtpIpClient:
    def __init__(self, host, port=PORT, name='a7r-bracket', timeout=5.0):
        self.host, self.port, self.name, self.timeout = host, port, name, timeout
        self.main = None
        self.evt = None
        self.tid = 0
        self.conn_id = 0
        self.camera_name = ''

    def _sock(self):
        s = socket.create_connection((self.host, self.port), self.timeout)
        s.settimeout(self.timeout)
        return s

    def _read(self, s):
        head = self._exact(s, 8)
        length, ptype = struct.unpack('<II', head)
        body = self._exact(s, length - 8) if length > 8 else b''
        return ptype, body

    @staticmethod
    def _exact(s, n):
        buf = b''
        while len(buf) < n:
            chunk = s.recv(n - len(buf))
            if not chunk:
                raise ConnectionError('peer closed')
            buf += chunk
        return buf

    def connect(self):
        self.main = self._sock()
        guid = uuid.uuid4().bytes_le
        body = guid + utf16_name(self.name)
        self.main.sendall(hdr(8 + len(body), T_INITCMDREQ) + body)
        t, b = self._read(self.main)
        if t != T_INITCMDACK:
            raise ConnectionError('init cmd ack expected, got %d' % t)
        self.conn_id = struct.unpack('<I', b[:4])[0]
        self.camera_name = b[20:].decode('utf-16-le', 'replace').rstrip('\x00')
        self.evt = self._sock()
        self.evt.sendall(hdr(12, T_INITEVENTREQ) + struct.pack('<I', self.conn_id))
        t, b = self._read(self.evt)
        if t != T_INITEVENTACK:
            raise ConnectionError('init event ack expected, got %d' % t)
        code, _ = self.op(OP_OPENSESSION, [1])
        if code != RESP_OK:
            raise ConnectionError('OpenSession failed 0x%04x' % code)
        for op, params in ((OP_SDIOCONNECT, [1, 0, 0]), (OP_SDIOCONNECT, [2, 0, 0]),
                           (OP_SDIOGETEXTDEVINFO, [0x12C, 0, 0]), (OP_SDIOCONNECT, [3, 0, 0]),
                           (OP_SDIOGETEXTDEVINFO, [0x12C, 0, 0])):
            code, _ = self.op(op, params)
            if code != RESP_OK:
                raise ConnectionError('SDIO init 0x%04x failed 0x%04x' % (op, code))
        return self.camera_name

    def op(self, opcode, params=(), payload=None):
        """Send an operation; return (resp_code, response_data)."""
        self.tid += 1
        tid = self.tid
        phase = 1 if payload is not None else 0
        body = struct.pack('<IHI', phase, opcode, tid) + b''.join(struct.pack('<I', p) for p in params)
        self.main.sendall(hdr(8 + len(body), T_OPERREQ) + body)
        if payload is not None:
            self.main.sendall(hdr(20, T_STARTDATA) + struct.pack('<III', tid, len(payload), 0))
            self.main.sendall(hdr(12 + len(payload), T_DATA) + struct.pack('<I', tid) + payload)
            self.main.sendall(hdr(12, T_ENDDATA) + struct.pack('<I', tid))
        data = b''
        while True:
            t, b = self._read(self.main)
            if t == T_OPERRESP:
                return struct.unpack('<H', b[:2])[0], data
            if t == T_STARTDATA:
                data = b''
            elif t == T_DATA:
                data += b[4:]
            elif t == T_ENDDATA:
                pass
            elif t == T_INITFAILED:
                raise ConnectionError('init failed')

    def events(self, timeout=0.5):
        """Drain pending events from the event socket; return list of (code, params)."""
        import select
        out = []
        while True:
            r, _, _ = select.select([self.evt], [], [], timeout if not out else 0)
            if not r:
                break
            t, b = self._read(self.evt)
            if t == T_EVENT:
                code = struct.unpack('<H', b[:2])[0]
                params = [struct.unpack('<I', b[i:i + 4])[0] for i in range(2, len(b) - 3, 4)]
                out.append((code, params))
        return out

    def wait_object_added(self, timeout=10.0):
        import time
        end = time.time() + timeout
        while time.time() < end:
            for code, params in self.events(timeout=0.2):
                if code == EV_OBJECTADDED:
                    return params
        raise TimeoutError('no ObjectAdded within %.1fs' % timeout)

    def close(self):
        for s in (self.main, self.evt):
            if s:
                try:
                    s.close()
                except OSError:
                    pass
        self.main = self.evt = None

    # --- Sony helpers ---
    def set_focus_mode(self, mf):
        code, _ = self.op(OP_SETDEVPROPVALUE, [PROP_FOCUSMODE], struct.pack('<H', 4 if mf else 1))
        return code == RESP_OK

    def focus_step(self, step):
        code, _ = self.op(OP_SETCONTROLDEVICEB, [PROP_MANUALFOCUSSTEP], struct.pack('<h', step))
        return code == RESP_OK

    def capture(self):
        code, _ = self.op(OP_SETCONTROLDEVICEB, [PROP_CAPTURE], bytes([2, 0]))
        return code == RESP_OK

    def shutter_release(self):
        code, _ = self.op(OP_SETCONTROLDEVICEB, [PROP_CAPTURE], bytes([1, 0]))
        return code == RESP_OK

    def object_in_memory(self):
        code, data = self.op(OP_GETDEVPROPVALUE, [PROP_OBJECTINMEMORY])
        if code != RESP_OK or len(data) < 4:
            return None
        return struct.unpack('<I', data[:4])[0]

    def focus_distance(self):
        code, data = self.op(OP_GETDEVPROPVALUE, [PROP_MANUALFOCUSDIST])
        if code != RESP_OK or len(data) < 4:
            return None
        return struct.unpack('<I', data[:4])[0]

    def reconnect(self, tries=3, backoff=2.0):
        """Redo the full init handshake after a drop (official-app behaviour; no power cycle)."""
        import time
        self.close()
        for i in range(tries):
            try:
                return self.connect()
            except (OSError, ConnectionError, TimeoutError):
                if i + 1 == tries:
                    raise
                time.sleep(backoff * (i + 1))
