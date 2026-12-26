"""Offline unittest for senser_session / svc_daemon (no hardware)."""
import os, re, sys, tempfile, types, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import senser_session as ss

class FakeDev:
    def __init__(self, out=b"hello\n", no_end=False):
        self.typed = b""; self.writes = []; self.out = out; self.no_end = no_end
        self.done = False; self.pos = 0; self.pending = b""
    def writeTerminal(self, data):
        self.writes.append(data); self.typed += data
        if b"\n" in self.typed and not self.done:
            line = self.typed.decode().strip()
            m = re.match(r'^echo B""EG_(\d+); (.*?); echo E""ND_\1$', line)
            n = int(m.group(1))
            self.done = True
            self.pending = b"BEG_%d\r\n" % n + self.out + (b"END_%d\r\n" % n if not self.no_end else b"")
    def readTerminal(self):
        if not self.done: return b""
        stream = self.typed + self.pending  # echo ON: typed text plus shell output
        chunk = stream[self.pos:self.pos + 32]; self.pos += len(chunk)
        return chunk

def make_senser(dev, cam=None):
    s = ss.Senser.__new__(ss.Senser)
    s.backend = None; s.driver = None; s.dev = dev; s.cam = cam or types.SimpleNamespace()
    s._counter = 0
    return s

class TestRun(unittest.TestCase):
    def test_marker_logic_and_slices(self):
        dev = FakeDev(out=b"hello\n")
        with mock.patch("time.sleep") as ms:
            s = make_senser(dev)
            out = s.run("ls -la", timeout=2.0)
        self.assertEqual(out, "hello")
        for w in dev.writes: self.assertLessEqual(len(w), 16)
        self.assertTrue(ms.call_count >= len(dev.writes) - 1)
        # echo of typed text must never satisfy the marker search
        self.assertNotIn(b"BEG_0", dev.typed); self.assertNotIn(b"END_0", dev.typed)

    def test_timeout_when_end_never_arrives(self):
        dev = FakeDev(no_end=True)
        with mock.patch("time.sleep"):
            s = make_senser(dev)
            with self.assertRaises(TimeoutError) as ctx:
                s.run("ls", timeout=0.2)
        self.assertIn("hello", str(ctx.exception))

class TestPushPull(unittest.TestCase):
    def test_push_validation(self):
        s = make_senser(FakeDev()); s.cam = types.SimpleNamespace(writeFile=lambda r, d: None)
        with tempfile.TemporaryDirectory() as td:
            local = os.path.join(td, "f"); open(local, "wb").write(b"x" * 10)
            self.assertEqual(s.push(local, "/tmp_bt/md"), 10)
            for bad in ("/tmp/x", "/tmp_bt/../etc/passwd", "rel/path", "//tmp_bt/x"):
                with self.assertRaises(ValueError): s.push(local, bad)

    def test_pull_refuses_overwrite_and_part(self):
        cam = types.SimpleNamespace(readFile=lambda r: b"data123")
        s = make_senser(FakeDev(), cam=cam)
        with tempfile.TemporaryDirectory() as td:
            local = os.path.join(td, "out")
            self.assertEqual(s.pull("/tmp_bt/x", local), 7)
            self.assertEqual(open(local, "rb").read(), b"data123")
            with self.assertRaises(ValueError): s.pull("/tmp_bt/x", local)

class TestDenylist(unittest.TestCase):
    def test_denylist_and_force(self):
        dev = FakeDev(); s = make_senser(dev)
        with mock.patch("time.sleep"):
            for bad in ("rm -rf /tmp_bt/x", "mount /tmp_bt/x", "dd if=/tmp_bt/a of=/tmp_bt/b", "cat /tmp/x"):
                with self.assertRaises(ValueError): s.run(bad)
            out = s.run("rm -rf /tmp_bt/x", force=True)  # allowed via force
        self.assertEqual(out, "hello")

class TestReadOnlyBackup(unittest.TestCase):
    def test_no_write_methods(self):
        # bkr is the only backup accessor exposed on Senser; nothing may write, save or delete
        for name in ("writeBackup", "saveBackup", "setBackupPresetData", "setBackupId1",
                     "deleteFile", "writeMemory", "readBackup"):
            self.assertFalse(hasattr(ss.Senser, name), name)

    def test_bkr_delegates_and_validates(self):
        cam = types.SimpleNamespace(readBackup=lambda i: bytes([i & 0xff]))
        s = make_senser(FakeDev(), cam=cam)
        self.assertEqual(s.bkr(0x20008), b"\x08")
        for bad in (-1, 0x100000000, "0x20008", None):
            with self.assertRaises(ValueError): s.bkr(bad)

    def test_probe_delegates_and_validates(self):
        calls = []
        cam = types.SimpleNamespace(_sendProductInfoPacket=lambda c, k, d: calls.append((c, k, d)) or b"\x00")
        s = make_senser(FakeDev(), cam=cam)
        self.assertEqual(s.probe(b"\x01" + b"\0" * 15), b"\x00")
        self.assertEqual(calls, [(0x0000, 0xa700, b"\x01" + b"\0" * 15)])
        for bad in (b"", b"x" * 65, "01"):
            with self.assertRaises((ValueError, TypeError)): s.probe(bad)

class FakeWinregModule:
    HKEY_LOCAL_MACHINE = "HKLM"
    def __init__(self, keys): self.keys = keys
    def OpenKey(self, root, path):
        if isinstance(root, str):
            entries = self.keys.get(path)
            if entries is None: raise OSError("missing key")
            return FakeParent(entries)
        for e in root.entries:
            if e["name"] == path: return FakeSub(e["service"])
        raise OSError("missing subkey")
    def QueryInfoKey(self, key): return (len(key.entries), 0, 0)
    def EnumKey(self, key, i): return key.entries[i]["name"]
    def QueryValueEx(self, sub, name): return (sub.service, 1)
class FakeParent:
    def __init__(self, entries): self.entries = entries
    def Close(self): pass
class FakeSub:
    def __init__(self, service): self.service = service
    def __enter__(self): return self
    def __exit__(self, *a): return False

class TestRegistry(unittest.TestCase):
    def test_instances_and_device_path(self):
        keys = {r"SYSTEM\CurrentControlSet\Enum\USB\VID_054C&PID_0336": [
            {"name": "6&28cedd2c&0&7", "service": "WINUSB"},
            {"name": "stale1", "service": "USBSTOR"}]}
        fake = FakeWinregModule(keys)
        with mock.patch.object(ss, "winreg", fake):
            self.assertEqual(ss.instances(0x054c, 0x0336), [("6&28cedd2c&0&7", "WINUSB"), ("stale1", "USBSTOR")])
            with mock.patch.object(ss, "present_instances", return_value=["6&28CEDD2C&0&7"]):
                path = ss.device_path(0x054c, 0x0336)
            # a registry entry of an unplugged device must not count as present
            with mock.patch.object(ss, "present_instances", return_value=[]):
                self.assertIsNone(ss.device_path(0x054c, 0x0336))
        self.assertIn("VID_054C&PID_0336#6&28cedd2c&0&7", path)
        with mock.patch.object(ss, "winreg", FakeWinregModule({})):
            self.assertEqual(ss.instances(0x054c, 0x0336), [])
            self.assertIsNone(ss.device_path(0x054c, 0x0336))

    def test_present_instances_runs_on_this_machine(self):
        # real call into cfgmgr32 (read-only): must return a list of strings, empty when no such device is plugged in
        r = ss.present_instances(0x1234, 0x5678)
        self.assertEqual(r, [])
        self.assertIsInstance(ss.present_instances(0x054c, 0x0bff), list)

class TestConsoleRunner(unittest.TestCase):
    def test_quoting_and_output_capture_without_elevation(self):
        # runs the real pmca-console with a harmless flag through the same cmd.exe/PowerShell quoting, just not elevated
        rc, text = ss._console_elevated(["--version"], 60, elevate=False)
        self.assertEqual(rc, 0, text)
        self.assertIn("pmca", text.lower())

class TestDaemonParsing(unittest.TestCase):
    def test_cmds_txt_parsing(self):
        import svc_daemon as sd
        with tempfile.TemporaryDirectory() as td:
            cmd = os.path.join(td, "cmds.txt")
            with open(cmd, "w") as f: f.write("# comment\n\nhasp\npush a b\npartial line without newline")
            lines, pos = sd.read_new_lines(cmd, 0)
            self.assertEqual(lines, ["hasp", "push a b"])            # comment, blank line and the partial last line are not executed
            with open(cmd, "a") as f: f.write("\nquit\n")
            lines2, pos2 = sd.read_new_lines(cmd, pos)
            self.assertEqual(lines2, ["partial line without newline", "quit"])   # the partial line completes later
            self.assertEqual(sd.read_new_lines(cmd, pos2)[0], [])
        import shlex
        self.assertEqual(shlex.split('"remote dir/x" local'), ["remote dir/x", "local"])
        with self.assertRaises(ValueError): shlex.split('"unterminated')

    def test_verbs(self):
        import svc_daemon as sd
        self.assertEqual(sd.parse_verb("quit-leave"), ("quit-leave", ""))     # must not be read as "quit"
        self.assertEqual(sd.parse_verb("sh! ls /tmp_bt"), ("sh!", "ls /tmp_bt"))
        self.assertEqual(sd.parse_verb('push "a b.elf" /tmp_bt/md'), ("push", '"a b.elf" /tmp_bt/md'))

    def test_backup_id(self):
        import svc_daemon as sd
        self.assertEqual(sd.backup_id("0x20008"), 0x20008)
        self.assertEqual(sd.backup_id("131080"), 0x20008)
        for bad in ("", "0x", "-1", "0x100000000", "abc"):
            with self.assertRaises(ValueError): sd.backup_id(bad)

if __name__ == "__main__":
    unittest.main()
