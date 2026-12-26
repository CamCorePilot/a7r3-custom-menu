"""Offline fault injection. No imports from the USB backend."""
import unittest
import sys
from unittest.mock import Mock, patch
import deploy_so as d

OLD = '91a8826d273274cae7026530df0ee67ce2b0b45b'


class Fake:
    def __init__(self):
        self.calls = []
        self.ro = True
        self.files = dict(d.BASE)
        self.files[d.TARGET] = self.files[d.TARGET+'.good'] = OLD
        self.fail = ''
        self.charge = '80'
        self.corrupt = False
        self.stuck = False

    def push(self, src, dest):
        self.files[dest] = d.SHA1
        return 220844

    def run(self, line, **kw):
        assert len(line) + 34 <= 200
        assert line.endswith(') && echo R3_SUCCESS')
        cmd = line[1:line.rindex(') && echo')]
        self.calls.append(cmd)
        if self.fail and self.fail in cmd:
            return 'error'
        out = ''
        if cmd == 'cat /proc/mounts':
            opts = 'ro' if self.ro else 'rw'
            out = f'/dev/nflasha15 /usr ext2 {opts} 0 0\ntmpfs /tmp_bt tmpfs rw 0 0'
        elif cmd.startswith('busybox sha1sum'):
            f = cmd.split()[-1]
            if f not in self.files:
                return 'No such file'
            out = self.files[f] + '  ' + f
        elif cmd.endswith('/capacity'):
            out = self.charge
        elif cmd.endswith('/type'):
            out = 'Battery'
        elif 'remount,rw' in cmd:
            self.ro = False
        elif 'remount,ro' in cmd:
            self.ro = not self.stuck
        elif cmd.startswith(('cp ', 'mv ')):
            op, src, dst = cmd.split()
            self.files[dst] = '0'*40 if self.corrupt and op == 'cp' else self.files[src]
        return out + '\nR3_SUCCESS'


class Test(unittest.TestCase):
    def setUp(self):
        self.s = Fake()
        self.c = d.Camera(self.s)

    def upgrade(self):
        self.c.upgrade('dummy', *self.c.preflight())

    def tearDown(self):
        self.assertFalse(any('reboot' in c or 'a7r_menu_ok' in c for c in self.s.calls))
        self.assertFalse(any('.good' in c and c.startswith(('rm ', 'mv ', 'cp ')) for c in self.s.calls))

    def test_success(self):
        self.upgrade()
        self.assertTrue(self.s.ro)
        self.assertEqual(self.c.preflight(), (d.SHA1, OLD))

    def test_reject(self):
        for key in [*d.BASE, d.TARGET, d.TARGET+'.good']:
            for val in [None, '0'*40]:
                self.setUp()
                if val: self.s.files[key] = val
                else: del self.s.files[key]
                with self.assertRaises(RuntimeError): self.upgrade()
                self.assertFalse(any('remount' in c for c in self.s.calls))

    def test_power(self):
        for v in ['','-1','49','101','50%']:
            self.s.charge = v
            with self.assertRaises(RuntimeError): self.upgrade()
        self.assertFalse(any('remount' in c for c in self.s.calls))

    def test_errors(self):
        for step in ['test -s','remount,rw','cp ','chmod ','sync','mv ','remount,ro']:
            self.setUp()
            self.s.fail = step
            with self.assertRaises(RuntimeError): self.upgrade()
            if step != 'remount,ro':
                self.assertTrue(self.s.ro)
                self.assertEqual(self.s.files[d.TARGET], OLD)

    def test_corrupt(self):
        self.s.corrupt = True
        with self.assertRaises(RuntimeError): self.upgrade()
        self.assertTrue(self.s.ro)
        self.assertEqual(self.s.files[d.TARGET], OLD)

    def test_false_ro(self):
        self.s.stuck = True
        with self.assertRaises(RuntimeError): self.upgrade()

    def test_check(self):
        fake = Mock()
        fake.open_direct_session.return_value = self.s
        self.s.term_on = self.s.term_off = self.s.close = Mock()
        with patch.dict(sys.modules,svc_direct=fake), patch.object(d,'validate'), patch.object(sys,'argv',['test','dummy','--direct','--check']):
            with self.assertRaisesRegex(RuntimeError,'DIFFERENT'): d.main()
            self.s.files[d.TARGET] = d.SHA1
            self.assertEqual(d.main(),0)

if __name__ == '__main__':
    unittest.main()
