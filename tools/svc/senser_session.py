"""Senser session driver for the Sony A7R III service-mode terminal (WinUSB)."""
import ctypes, hashlib, os, re, subprocess, sys, tempfile, time, types, uuid, winreg
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import winusb_backend
try:
    import Cryptodome.Hash.SHA256  # noqa: F401
except ImportError:  # the only thing Sony-PMCA-RE needs from this package, and Python has it too
    sys.modules["Cryptodome"] = types.ModuleType("Cryptodome")
    sys.modules["Cryptodome.Hash"] = types.SimpleNamespace(SHA256=types.SimpleNamespace(new=hashlib.sha256))
from pmca.usb.sony import SonySenserAuthDevice, SonySenserDevice, SonySenserCamera

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CONSOLE = os.path.join(ROOT, "tools", "pmca-reloaded", "pmca-console.exe")
VID_MSC, PID_MSC = 0x054c, 0x0bff
VID_SVC, PID_SVC = 0x054c, 0x0336
INSTANCE_GUID = "{a5dcbf10-6530-11d2-901f-00c04fb951ed}"
EOL = b"\n"                       # ASSUMPTION: terminal expects LF line endings
MAX_SLICE = 16
MAX_LINE = 200
MAX_LOCAL = 900000
DENYLIST = ("rm ", "mv ", "dd ", "mount", "umount", "reboot", "poweroff", "halt",
            "mkfs", "fsck", "nandwrite", "flash_", ">/dev", "> /dev", "of=",
            "chmod -R", "/tmp/")

def instances(vid, pid):
    """Return [(instance_id, service)] from the registry; [] if key missing."""
    path = r"SYSTEM\CurrentControlSet\Enum\USB\VID_%04X&PID_%04X" % (vid, pid)
    try:
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, path)
    except OSError:
        return []
    out = []
    try:
        for i in range(winreg.QueryInfoKey(key)[0]):
            name = winreg.EnumKey(key, i)
            try:
                with winreg.OpenKey(key, name) as sub:
                    service = winreg.QueryValueEx(sub, "Service")[0]
                out.append((name, service))
            except OSError:
                pass
    finally:
        key.Close()
    return out

def present_instances(vid, pid):
    """Instance ids of devices with this VID/PID plugged in right now (the registry also keeps stale subkeys)."""
    cm = ctypes.WinDLL("cfgmgr32")
    flags = 0x101  # CM_GETIDLIST_FILTER_ENUMERATOR | CM_GETIDLIST_FILTER_PRESENT; works for devices that have no driver (no interface yet)
    n = ctypes.c_ulong(0)
    if cm.CM_Get_Device_ID_List_SizeW(ctypes.byref(n), "USB", flags): return []
    buf = ctypes.create_unicode_buffer(n.value)
    if cm.CM_Get_Device_ID_ListW("USB", buf, n.value, flags): return []
    want = ("VID_%04X&PID_%04X" % (vid, pid)).upper()
    parts = [d.split("\\") for d in buf[:n.value].split("\0")]
    return [p[2] for p in parts if len(p) == 3 and p[1].upper() == want]

def device_path(vid, pid):
    """Path of a plugged-in instance whose Service is WINUSB, else None."""
    here = {i.lower() for i in present_instances(vid, pid)}
    for inst, service in instances(vid, pid):
        if service == "WINUSB" and inst.lower() in here:
            return r"\\?\USB#VID_%04X&PID_%04X#%s#%s" % (vid, pid, inst, INSTANCE_GUID)
    return None

def _console_elevated(args, timeout, elevate=True):
    """Run pmca-console with administrator rights (Windows shows a UAC prompt); returns (exit code, its output).
    The driver commands refuse to run unelevated, and an elevated process cannot be piped, so cmd.exe redirects its output to a file."""
    out = os.path.join(tempfile.gettempdir(), "svc_console_%d.txt" % os.getpid())
    if os.path.exists(out): os.remove(out)
    inner = '"%s" %s > "%s" 2>&1' % (CONSOLE, " ".join('"%s"' % a for a in args), out)
    q = lambda s: "'" + s.replace("'", "''") + "'"
    ps = "$p = Start-Process -FilePath cmd.exe -ArgumentList '/c', %s %s -Wait -PassThru -WindowStyle Hidden; exit $p.ExitCode" % (q('"' + inner + '"'), "-Verb RunAs" if elevate else "")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout)
    got = open(out, "rb").read() if os.path.exists(out) else r.stdout + r.stderr
    return r.returncode, got.decode("utf-8", "replace").strip()[:400]

def bind(vid, pid, timeout=120.0):
    """Run pmca-console driver bind elevated and wait until the device opens; RuntimeError on failure."""
    rc, text = _console_elevated(["driver", "bind", "--yes", "--lang", "en-US", "--id", r"USB\VID_%04X&PID_%04X" % (vid, pid)], timeout)
    if rc != 0: raise RuntimeError("pmca-console driver bind failed (rc=%d): %s" % (rc, text))
    deadline = time.time() + timeout
    while time.time() < deadline:
        path = device_path(vid, pid)
        if path:
            try:
                b = winusb_backend.WinUsbBackend(path); b.close()
                return
            except Exception:
                pass
        time.sleep(0.5)
    raise RuntimeError("timed out waiting for VID_%04X&PID_%04X to be bound and openable" % (vid, pid))

def ensure_bound(vid, pid, timeout=120.0):
    """若设备已绑定 WINUSB 则直接返回路径，不再多开关句柄或重复调用 pmca-console 装驱动。"""
    path = device_path(vid, pid)
    if path:
        return path
    bind(vid, pid, timeout=timeout)
    return device_path(vid, pid)


def unbind():
    """Run pmca-console driver unbind elevated."""
    rc, text = _console_elevated(["driver", "unbind", "--yes", "--lang", "en-US"], 120)
    if rc != 0: raise RuntimeError("pmca-console driver unbind failed (rc=%d): %s" % (rc, text))

def _ps_elevated(code, timeout=90.0):
    """Run a PowerShell snippet elevated (UAC), output via file; returns (rc, text). Same pattern as _console_elevated."""
    script = os.path.join(tempfile.gettempdir(), "svc_ps_%d.ps1" % os.getpid())
    out = os.path.join(tempfile.gettempdir(), "svc_ps_%d.txt" % os.getpid())
    with open(script, "w", encoding="utf-8") as f: f.write(code)
    if os.path.exists(out): os.remove(out)
    outer = os.path.join(tempfile.gettempdir(), "svc_ps_%d.out" % os.getpid())
    inner = 'powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%s" > "%s" 2>&1' % (script, out)
    q = lambda s: "'" + s.replace("'", "''") + "'"
    ps = "$p = Start-Process -FilePath cmd.exe -ArgumentList '/c', %s -Verb RunAs -Wait -PassThru -WindowStyle Hidden; exit $p.ExitCode" % q('"' + inner + '"')
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, stdin=subprocess.DEVNULL, timeout=timeout)
    got = open(out, "rb").read() if os.path.exists(out) else r.stdout + r.stderr
    return r.returncode, got.decode("utf-8", "replace").strip()[:400]

def usb_cycle(vid, pid, log=print):
    """Software replug: disable+re-enable the camera's USB device node (elevated). Equivalent to unplugging the
    cable for this device only (other USB devices stay up). The camera re-enumerates in its default USB mode."""
    ids = present_instances(vid, pid)
    if not ids:
        log("usb_cycle: no present instance of VID_%04X&PID_%04X" % (vid, pid)); return False
    dev = "USB\\VID_%04X&PID_%04X\\%s" % (vid, pid, ids[0])
    code = ("$ErrorActionPreference='Stop'\n"
            "Disable-PnpDevice -InstanceId '%s' -Confirm:$false\n"
            "Start-Sleep -Milliseconds 1500\n"
            "Enable-PnpDevice -InstanceId '%s' -Confirm:$false\n"
            "Write-Output CYCLE_OK\n" % (dev, dev))
    try:
        rc, text = _ps_elevated(code, 90)
        ok = "CYCLE_OK" in text
        log("usb_cycle %s rc=%d ok=%s" % (dev, rc, ok))
        return ok
    except Exception as e:  # noqa: BLE001
        log("usb_cycle error: %r" % (e,)); return False

class Senser:
    def __init__(self, backend, driver, dev=None, cam=None):
        self.backend = backend; self.driver = driver
        self.dev = dev if dev is not None else SonySenserDevice(driver)
        self.cam = cam if cam is not None else SonySenserCamera(self.dev)
        self._counter = 0

    @classmethod
    def attach(cls, authenticate=True):
        """Open the already-bound service-mode device and start/authenticate it (tolerates already-authenticated sessions)."""
        path = device_path(VID_SVC, PID_SVC)
        if not path and present_instances(VID_SVC, PID_SVC):  # service mode is up but no driver yet
            path = ensure_bound(VID_SVC, PID_SVC)
        if not path: raise RuntimeError("no service-mode instance found")
        backend, driver = winusb_backend.open_camera(path)
        auth = SonySenserAuthDevice(driver); auth.start()
        if authenticate:
            try:
                auth.authenticate()
            except Exception:
                # 相机若已在已认证服务会话中，重认会返回 None；用只读 hasp() 探活确认通道是否其实可用
                s = cls(backend, driver)
                try:
                    s.hasp()
                    return s
                except Exception:
                    backend.close()
                    raise
        return cls(backend, driver)

    @staticmethod
    def _wait_svc(seconds):
        deadline = time.time() + seconds
        while time.time() < deadline:
            if present_instances(VID_SVC, PID_SVC): return True
            time.sleep(0.5)
        return False

    @classmethod
    def _from_msc_once(cls, log=print, wait=15):
        if present_instances(VID_SVC, PID_SVC):
            log("service-mode device already present; attaching...")
            return cls.attach()
        log("ensuring MSC WinUSB binding (VID_%04X&PID_%04X)..." % (VID_MSC, PID_MSC))
        path = ensure_bound(VID_MSC, PID_MSC)
        backend, driver = winusb_backend.open_camera(path)
        auth = SonySenserAuthDevice(driver); auth.start(); auth.authenticate()
        log("switched to service mode; closing handle and waiting for re-enumeration...")
        backend.close()
        if not cls._wait_svc(wait):
            raise RuntimeError("camera did not re-enumerate as service mode device")
        time.sleep(1.0)   # 等待 Windows WinUSB 设备接口就绪，避免刚枚举瞬间报 error 433
        log("ensuring service-mode WinUSB binding...")
        ensure_bound(VID_SVC, PID_SVC)
        return cls.attach()

    @classmethod
    def from_msc(cls, log=print):
        """Switch a mass-storage camera into service mode and attach to it.
        首次切换超过 15s 未枚举 PID 0336 时直接执行软件 USB 重插（免手工拔线）再重试，避免死等。"""
        try:
            return cls._from_msc_once(log, 15)
        except Exception as e:  # noqa: BLE001
            log("first switch attempt failed: %s" % (e,))
        if present_instances(VID_SVC, PID_SVC):
            try:
                return cls.attach()
            except Exception as e:  # noqa: BLE001
                log("stale service-mode session (%s); software USB replug..." % (e,))
                usb_cycle(VID_SVC, PID_SVC, log=log)
                time.sleep(3)
        else:
            log("escalating: software USB replug of the camera node...")
            usb_cycle(VID_MSC, PID_MSC, log=log)
            time.sleep(3)
        return cls._from_msc_once(log, 20)

    def hasp(self):
        """Return the camera's HASP bytes."""
        return self.cam.readHasp()

    def bkr(self, id):
        """Read backup property `id` (read-only); returns raw bytes."""
        if not isinstance(id, int) or not 0 <= id <= 0xffffffff:
            raise ValueError("backup id must be an int in 0..0xffffffff")
        return self.cam.readBackup(id)

    def probe(self, data):
        """Send the ProductInfo packet to the on-camera bring-up probe (libproA7.so / commandA700)."""
        data = bytes(data)
        if not 0 < len(data) <= 1024:
            raise ValueError("probe payload must be 1..1024 bytes")
        return self.cam._sendProductInfoPacket(0x0000, 0xa700, data)

    def pcmd(self, command, data):
        """Send a plugin ProductInfo command (category 0), only for the allow-listed test modules."""
        if command >> 8 not in (0xA7, 0xFA, 0xBC, 0xBF, 0xBD, 0xF9):
            raise ValueError("plugin command group not allowed")
        data = bytes(data)
        if not 0 < len(data) <= 1024:
            raise ValueError("payload must be 1..1024 bytes")
        return self.cam._sendProductInfoPacket(0x0000, command, data)

    def praw(self, command, data):
        """Raw ProductInfo round trip: returns (status, bytes) even when status != 1."""
        if command >> 8 not in (0xA7, 0xFA, 0xBC, 0xBF, 0xBD, 0xF9):
            raise ValueError("plugin command group not allowed")
        data = bytes(data)
        if not 0 < len(data) <= 1024:
            raise ValueError("payload must be 1..1024 bytes")
        header = self.cam.CommandHeader.pack(category=0, command=command)
        return self.dev.sendSenserPacket(0x10, header + data)

    def push(self, local, remote):
        """Write `local` to `remote` on /tmp_bt/; returns bytes written."""
        if not isinstance(remote, str) or not (remote.startswith("/tmp_bt/") or remote == "/tmp/profile"):
            raise ValueError("remote must start with /tmp_bt/")
        if ".." in remote.split("/"): raise ValueError("remote contains .. segment")
        if "\0" in remote: raise ValueError("remote contains NUL")
        with open(local, "rb") as f: data = f.read()
        if len(data) > MAX_LOCAL: raise ValueError("local file too large (%d bytes)" % len(data))
        self.cam.writeFile(remote, data)
        return len(data)

    def pull(self, remote, local):
        """Read `remote` into `local` (refuses to overwrite; writes via .part then replaces)."""
        if os.path.exists(local): raise ValueError("local file exists: %s" % local)
        data = self.cam.readFile(remote)
        tmp = local + ".part"
        with open(tmp, "wb") as f: f.write(data)
        os.replace(tmp, local)
        return len(data)

    def term_on(self): self.cam.setTerminalEnable(False); self.cam.setTerminalEnable(True)
    def term_off(self): self.cam.setTerminalEnable(False)
    def term_reset(self): self.cam.setTerminalEnable(False); self.cam.setTerminalEnable(True)

    def run(self, cmd, timeout=10.0, force=False):
        """Run `cmd` on the terminal via marker protocol; returns output text."""
        if not force:
            for bad in DENYLIST:
                if bad in cmd: raise ValueError("forbidden command substring: %s" % bad)
        n = self._counter; self._counter += 1
        if "BEG_%d" % n in cmd or "END_%d" % n in cmd: raise ValueError("command contains marker text")
        line = 'echo B""EG_%d; %s; echo E""ND_%d' % (n, cmd, n)
        if len(line) > MAX_LINE: raise ValueError("command line too long (>200 chars)")
        if not line.isascii() or any(c in line for c in "\t\r\n\0"): raise ValueError("command must be ASCII on one line without tabs")
        empty = 0
        for _ in range(200):  # a chatty terminal must not stall us forever
            d = self.dev.readTerminal()
            if not d:
                empty += 1
                if empty >= 2: break
            else: empty = 0
        text = line.encode("ascii") + EOL
        for i in range(0, len(text), MAX_SLICE):
            self.dev.writeTerminal(text[i:i + MAX_SLICE])
            time.sleep(0.002)
        data = b""; deadline = time.time() + timeout
        begi = endi = -1
        while time.time() < deadline:
            d = self.dev.readTerminal()
            if d: data += d
            begi = data.find(b"BEG_%d" % n)
            endi = data.find(b"END_%d" % n, begi + 1) if begi >= 0 else -1
            if begi >= 0 and endi >= 0: break
        if begi < 0 or endi < 0: raise TimeoutError(data.decode("utf-8", "replace"))
        out = data[begi + len(b"BEG_%d" % n):endi]
        return out.decode("utf-8", "replace").replace("\r\n", "\n").strip()

    def close(self, leave_service_mode=False):
        """Optionally stop the service session and always close the backend."""
        if leave_service_mode:
            try: SonySenserAuthDevice(self.driver).stop()
            except Exception: pass
        self.backend.close()
