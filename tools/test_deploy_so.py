"""Offline tests for the .new+mv deploy sequence in deploy_so.py (no camera, fake send)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import deploy_so as d

OK = '[t] OK %s'


class Fake:
    def __init__(self, new_sha, final_sha=None, space=True, drop_reboot=False):
        self.cmds = []
        self.new_sha = new_sha
        self.final_sha = new_sha if final_sha is None else final_sha
        self.space = space
        self.drop_reboot = drop_reboot

    def send(self, cmd, verb, timeout=10):
        self.cmds.append(cmd)
        if 'sha1sum' in cmd:
            h = self.new_sha if cmd.rstrip().endswith('.new') else self.final_sha
            return OK % ('sh! %s  %s' % (h, cmd.split()[-1]))
        if 'dd if=' in cmd:
            kb = int(cmd.split('count=')[1].split()[0])
            return OK % ('sh! %d+0 records out' % (kb if self.space else 1))
        if 'reboot' in cmd and self.drop_reboot:
            return None
        return OK % ('sh! ' + cmd[:40])

    def idx(self, needle):
        for i, c in enumerate(self.cmds):
            if needle in c:
                return i
        return -1


class T(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.so = Path(td.name) / 'x.so'
        self.so.write_bytes(b'\x7fELF' + b'x' * 4096)
        self.want = 'a' * 40

    def dep(self, fake, reboot=True):
        return d.deploy(self.so, 'lib.so', self.want, fake.send, sleep=lambda s: None,
                        reboot=reboot, now=lambda: 1234)

    def test_happy_path_order(self):
        f = Fake(self.want)
        self.dep(f)
        i_push = f.idx('push "')
        i_cp = f.idx('cp /tmp_bt/')
        i_sha_new = f.idx('sha1sum /usr/lib/lib.so.new')
        i_mv = f.idx('mv /usr/lib/lib.so.new')
        i_mark = f.idx('/tmp/a7r_menu_ok')
        i_ro = f.idx('remount,ro')
        i_reboot = f.idx('reboot')
        for a, b in ((i_push, i_cp), (i_cp, i_sha_new), (i_sha_new, i_mv), (i_mv, i_mark),
                     (i_mark, i_ro), (i_ro, i_reboot)):
            self.assertTrue(0 <= a < b, (a, b, f.cmds))
        self.assertTrue(any('remount,rw' in c for c in f.cmds[:i_cp]))
        self.assertFalse(any('cat >' in c for c in f.cmds))

    def test_new_sha_mismatch_aborts_no_reboot(self):
        f = Fake('b' * 40)
        with self.assertRaises(SystemExit):
            self.dep(f)
        self.assertEqual(f.idx('mv /usr/lib/lib.so.new'), -1)
        self.assertEqual(f.idx('reboot'), -1)
        self.assertEqual(f.idx('/tmp/a7r_menu_ok'), -1)
        self.assertNotEqual(f.idx('rm -f /usr/lib/lib.so.new'), -1)

    def test_space_precheck_aborts_before_push(self):
        f = Fake(self.want, space=False)
        with self.assertRaises(SystemExit):
            self.dep(f)
        self.assertEqual(f.idx('push "'), -1)
        self.assertEqual(f.idx('cp /tmp_bt/'), -1)
        self.assertEqual(f.idx('reboot'), -1)

    def test_final_sha_mismatch_aborts_no_reboot(self):
        f = Fake(self.want, final_sha='c' * 40)
        with self.assertRaises(SystemExit):
            self.dep(f)
        self.assertNotEqual(f.idx('mv /usr/lib/lib.so.new'), -1)
        self.assertEqual(f.idx('reboot'), -1)
        self.assertEqual(f.idx('/tmp/a7r_menu_ok'), -1)

    def test_no_reboot_flag(self):
        f = Fake(self.want)
        self.dep(f, reboot=False)
        self.assertEqual(f.idx('reboot'), -1)
        self.assertNotEqual(f.idx('/tmp/a7r_menu_ok'), -1)

    def test_marker_order_survives_link_drop(self):
        f = Fake(self.want, drop_reboot=True)
        self.dep(f)  # reboot send returning None must not fail the deploy
        self.assertNotEqual(f.idx('/tmp/a7r_menu_ok'), -1)

    def test_check_mode(self):
        f = Fake(self.want)
        self.assertTrue(d.check('lib.so', self.want, f.send))
        f2 = Fake('d' * 40)
        self.assertFalse(d.check('lib.so', self.want, f2.send))


if __name__ == '__main__':
    unittest.main(verbosity=2)
