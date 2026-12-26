"""Offline tests: PtpIpClient against SimCamera over real localhost TCP (no camera, no Wi-Fi)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ptpip import PtpIpClient, PROP_OBJECTINMEMORY, OP_GETDEVPROPVALUE  # noqa: E402
from simcamera import SimCamera  # noqa: E402


class T(unittest.TestCase):
    def setUp(self):
        self.sim = SimCamera()
        self.port = self.sim.start()
        self.c = PtpIpClient('127.0.0.1', self.port, timeout=3)

    def tearDown(self):
        self.c.close()
        self.sim.stop()

    def test_handshake(self):
        name = self.c.connect()
        self.assertEqual(name, 'ILCE-7RM3-SIM')
        self.assertEqual(self.c.conn_id, 1)

    def test_mf_step_capture_signal(self):
        self.c.connect()
        self.assertTrue(self.c.set_focus_mode(True))
        self.assertEqual(self.sim.focus_mode, 4)
        self.assertTrue(self.c.focus_step(3))
        self.assertEqual(self.sim.steps, [3])
        self.assertTrue(self.c.capture())
        self.assertEqual(self.sim.captures, 1)
        params = self.c.wait_object_added(timeout=3)
        self.assertEqual(params, [0x00010001])
        self.assertEqual(self.c.object_in_memory(), 0)

    def test_bracket_loop(self):
        self.c.connect()
        self.c.set_focus_mode(True)
        for _ in range(3):
            self.assertTrue(self.c.capture())
            self.c.wait_object_added(timeout=3)
            self.assertTrue(self.c.focus_step(3))
        self.assertEqual(self.sim.captures, 3)
        self.assertEqual(self.sim.steps, [3, 3, 3])

    def test_negative_step(self):
        self.c.connect()
        self.assertTrue(self.c.focus_step(-7))
        self.assertEqual(self.sim.steps, [-7])

    def test_unsupported_op(self):
        self.c.connect()
        code, _ = self.c.op(0x9999, [])
        self.assertEqual(code, 0x2005)

    def test_wait_timeout_without_capture(self):
        self.c.connect()
        with self.assertRaises(TimeoutError):
            self.c.wait_object_added(timeout=0.5)

    def test_focus_distance_and_dry_run(self):
        from bracket import run
        self.c.connect()
        self.assertEqual(self.c.focus_distance(), 20)
        n = run(self.c, 4, 3, 0.0, dry_run=True)
        self.assertEqual(n, 3)
        self.assertEqual(self.sim.captures, 0)
        self.assertEqual(self.sim.steps, [3, 3, 3])
        self.assertEqual(self.sim.focus_dist, 29)

    def test_rewind_returns_to_start(self):
        from bracket import run
        self.c.connect()
        run(self.c, 4, 3, 0.0, rewind=True)
        self.assertEqual(self.sim.captures, 4)
        self.assertEqual(self.sim.focus_dist, 20)
        self.assertEqual(self.sim.steps, [3, 3, 3, -3, -3, -3])

    def test_stop_nochange_at_limit(self):
        from bracket import run
        self.c.connect()
        self.sim.focus_dist = 98
        n = run(self.c, 20, 7, 0.0, stop_nochange=True)
        self.assertLess(n, 20)
        self.assertEqual(self.sim.focus_dist, 100)


if __name__ == '__main__':
    unittest.main(verbosity=2)
