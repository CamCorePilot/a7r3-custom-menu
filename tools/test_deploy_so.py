"""Offline test of deploy_so.py on a simulated camera. No USB, no device, no release files needed.

The simulation has what the installer depends on: hard links, free space, the kernel's refusal to go read-only
while a file without a name is in use, what gets loaded at start-up, the guard that undoes a failed start, and Sony's
quick-start image: while it is valid, every start brings back the factory /usr, whatever is in the flash memory.
"""
import contextlib
import hashlib
import io
import re
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import deploy_so as d

CONNECT = d.svc_direct.connect
READY = d.JOURNAL + '/ready.bin'
STOCK, EXTENDED = b'stock'.ljust(31), b'extended'.ljust(62)  # one byte stands for 1 KB
GUARD, WATCHDOG = b'/usr/bin/a7r-boot-guard-v21.elf', b'# a7r menu module boot watchdog.'


def menu(name, starts=True):
    return name.encode().ljust(210) + (b'+' if starts else b'-')


def digest(data):
    return hashlib.sha1(data).hexdigest()


class Unplugged(Exception):
    pass


class File:
    def __init__(self, data):
        self.data = data


class Sim:
    """Camera and USB session in one. `cut` = the command after which the cable comes off."""

    def __init__(self, stock=False, profile=GUARD, free=8000, installed=b'', image=None):
        self.image, self.hidden = stock if image is None else image, None  # hidden: the real /usr behind the image
        self.names = {d.FIRMWARE[0]: File(b'firmware'), d.IMDB: File(STOCK)}
        if not stock:
            for name, where, _, _ in d.PARTS:
                self.names[where + name] = File(name.encode())
            self.names[d.IMDB], self.names[d.STANDBY] = File(EXTENDED), File(STOCK)
            self.names[d.PROFILE], self.names[d.TARGET] = File(profile), File(installed or menu('old'))
            self.names[d.JOURNAL] = File(b'accepted')
        self.total = free + self.blocks()
        self.model, self.count, self.cut, self.half, self.log = b'ILCE-7RM3', 0, None, False, []
        self.online, self.writable, self.boots, self.maps, self.blank = True, False, 0, {}, ()
        self.boot()
        self.clock = 300.0

    # --- camera
    def blocks(self):
        files = {f for p, f in self.names.items() if p.startswith('/usr')} | set(getattr(self, 'maps', ()))
        return sum(len(f.data) for f in files)

    def boot(self):
        self.boots, self.clock, self.writable, self.watched = self.boots + 1, 0.0, False, False
        flash = self.hidden or {p: f for p, f in self.names.items() if p.startswith('/usr')}
        self.names = {p: f for p, f in self.names.items() if not p.startswith(('/tmp_bt/', '/usr'))}
        self.names.update({d.FIRMWARE[0]: File(b'firmware'), d.IMDB: File(STOCK)} if self.image else flash)
        self.hidden = flash if self.image else None
        self.names['/proc/mounts'] = File(b'/usr')
        loader = self.names[d.IMDB]
        assert loader.data in (STOCK, EXTENDED), 'camera does not start'
        self.maps = {loader: d.IMDB}
        if loader.data == EXTENDED:
            self.names[d.RECORD] = File(b'record')
            assert all(w + n in self.names for n, w, m, _ in d.PARTS if m and n.endswith('.so')), 'a part is missing'
            if d.TARGET in self.names and self.names[d.TARGET].data.endswith(b'+'):
                self.maps[self.names[d.TARGET]] = d.TARGET
                if self.names[d.TARGET].data not in self.blank:
                    self.names[READY] = File(b'\0' * 48 + self.boot_id().encode())
        self.start_script()

    def start_script(self):
        """The camera runs /etc/profile when it starts and again for every connection. One guard runs at a time."""
        if self.watched or self.names[d.IMDB].data != EXTENDED or GUARD not in self.names.get(d.PROFILE, File(b'')).data:
            return
        self.watched, self.accepted, self.since = True, False, self.clock
        if self.names.get(d.JOURNAL, File(b'accepted')).data != b'accepted':
            self.roll_back()
        else:
            self.names[d.JOURNAL] = File(b'started')

    def boot_id(self):
        return '%036d' % self.boots

    def roll_back(self):
        assert self.names[d.STANDBY].data == STOCK
        self.names[d.RETIRED], self.names[d.IMDB] = self.names[d.IMDB], self.names.pop(d.STANDBY)
        self.names[d.JOURNAL] = File(b'restored')
        self.online = False
        self.boot()

    def wait(self, seconds):
        self.clock += seconds
        if self.watched and not self.accepted:
            if d.TARGET in self.maps.values() and self.clock > 25:
                self.accepted, self.names[d.JOURNAL] = True, File(b'accepted')
            elif self.clock - self.since > 60:
                self.roll_back()

    def unlink(self, path):
        gone = self.names.pop(path, None)
        if gone and self.maps.get(gone) == path:
            self.maps[gone] = path + ' (deleted)'

    # --- session
    def connect(self):
        self.wait(35 if self.clock < 35 else 1)
        self.start_script()
        self.online = True
        return self

    def term_off(self):
        self.check()

    def close(self, leave_service_mode=False):
        self.online = False

    def bkr(self, number):
        assert number == d.MODEL
        return self.model.ljust(16, b'\0')

    def check(self):
        if not self.online:
            raise Unplugged()

    def push(self, local, remote):
        self.check()
        assert remote.startswith('/tmp_bt/') and b'/tmp_bt' in self.names['/proc/mounts'].data
        self.names[remote] = File(Path(local).read_bytes())

    def pull(self, remote, local):
        self.check()
        assert not Path(local).exists()
        Path(local).write_bytes(self.names[remote].data)

    def run(self, line, timeout=10, force=False):
        self.check()
        assert force and line.isascii() and len('echo B""EG_9999; %s; echo E""ND_9999' % line) <= 200, line
        self.count += 1
        self.wait(0.1)
        self.check()
        if line == 'echo 1 > /sys/power/image_drop; sync; reboot':
            self.image, line = False, 'sync; reboot'
        if line == 'sync; reboot':
            self.boot()
            self.online = False
            raise Unplugged()
        cmd = re.fullmatch(r'\((.*)\) && echo R3_SUCCESS', line)[1]
        self.log.append(cmd)
        cut = self.count == self.cut
        out = self.shell(cmd, cut and self.half)
        if cut:
            self.online = False
            raise Unplugged()
        return 'error' if out is None else (out + '\nR3_SUCCESS').strip()

    def shell(self, cmd, half):
        """Output of a command, None when it fails. `half`: the cable comes off while a file is being copied."""
        def on_usr(*paths):
            if any(p.startswith('/usr') for p in paths):
                assert self.writable, 'read-only: ' + cmd
                assert not self.hidden, 'the memory still has the old /usr: ' + cmd
        w = cmd.split()
        if m := re.fullmatch(r'if (.*) 2>/dev/null; then echo yes; else echo no; fi', cmd):
            return 'no' if self.shell(m[1], half) is None else 'yes'
        if m := re.fullmatch(r'busybox sha1sum (\S+) 2>/dev/null; true', cmd):
            return '%s  %s' % (digest(self.names[m[1]].data), m[1]) if m[1] in self.names else ''
        if m := re.fullmatch(r"busybox grep -l ' (\S+)\$' /proc/\[0-9\]\*/maps; true", cmd):
            return '/proc/150/maps' if m[1] in self.maps.values() else ''
        if m := re.fullmatch(r'busybox grep -q (\S+) (\S+)', cmd):
            return '' if m[2] in self.names and m[1].encode() in self.names[m[2]].data else None
        if cmd == d.IMAGE:
            return '' if self.image else None
        if w[:2] == ['test', '-e']:
            return '' if w[2] in self.names else None
        if m := re.fullmatch(r'ls (\S+) (\S+) 2>/dev/null; true', cmd):
            return '\n'.join(p for p in m.groups() if p in self.names)
        if cmd == 'cat /proc/uptime':
            return '%.2f 1.00' % self.clock
        if cmd == 'cat /proc/sys/kernel/random/boot_id':
            return self.boot_id()
        if cmd == 'busybox dd if=%s bs=1 skip=48 count=36 2>/dev/null; echo' % READY:
            return self.names.get(READY, File(b'')).data[48:].decode()
        if cmd.startswith('mount -o remount,'):
            if cmd.endswith(',ro /usr') and self.writable and not set(self.maps) <= set(self.names.values()):
                return None  # Device or resource busy
            self.writable = cmd.endswith(',rw /usr')
            return ''
        if cmd == 'mount -t tmpfs -o size=1024k tmpfs /tmp_bt':
            self.names['/proc/mounts'] = File(b'/usr /tmp_bt')
            return ''
        if cmd == 'sync':
            return ''
        if w[0] == 'cp':
            on_usr(w[2])
            data = self.names[w[1]].data
            self.unlink(w[2])
            room = self.total - self.blocks() if w[2].startswith('/usr') else len(data)
            self.names[w[2]] = File(data[:min(room, len(data) // 2 if half else len(data))])
            return '' if room >= len(data) else None
        if w[:2] in (['rm', '-f'], ['rm', '-rf']):
            on_usr(*w[2:])
            for path in w[2:] + [READY] * (w[1] == '-rf' and d.JOURNAL in w):
                self.unlink(path)
            return ''
        if w[:2] == ['busybox', 'ln']:
            on_usr(w[3])
            assert w[3] not in self.names
            self.names[w[3]] = self.names[w[2]]
            return ''
        if w[:2] == ['mv', '-f']:
            on_usr(w[3])
            self.unlink(w[3])
            self.names[w[3]] = moved = self.names.pop(w[2])
            if self.maps.get(moved) == w[2]:
                self.maps[moved] = w[3]
            return ''
        if w[0] == 'chmod' or w[:2] == ['busybox', 'chown']:
            on_usr(w[-1])
            assert not w[-1].startswith('/etc') and w[-1] in self.names
            return ''
        raise AssertionError('unknown command: ' + cmd)


class Test(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.pc = Path(folder.name)
        self.bundle = self.pc / 'bundle'
        self.bundle.mkdir()
        parts = []
        for name, where, mode, _ in d.PARTS:
            data = GUARD if name == 'profile' else name.encode()
            (self.bundle / name).write_bytes(data)
            parts.append((name, where, mode, hashlib.sha256(data).hexdigest()))
        for change in (
            patch.multiple(d, PARTS=tuple(parts), STOCK=digest(STOCK), EXTENDED=digest(EXTENDED), BACKUP=self.pc, FIRMWARE=(d.FIRMWARE[0], digest(b'firmware')), transform_imdb=lambda data: (EXTENDED, {}),
                           LOG=SimpleNamespace(open=lambda *a, **k: contextlib.nullcontext(io.StringIO()))),
            patch.object(d.svc_direct, 'connect', lambda: self.sim.connect()),
            patch.object(d.time, 'sleep', lambda seconds: self.sim.wait(seconds)),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            change.__enter__()
            self.addCleanup(change.__exit__, None, None, None)

    def do(self, action, data=b''):
        camera = d.Camera()
        try:
            if action == 'uninstall':
                return camera.uninstall()
            so = self.pc / d.MENU
            so.write_bytes(data or menu('new'))
            camera.install(so, self.bundle)
        finally:
            camera.close()

    def installed(self, data):
        s = self.sim
        self.assertEqual(s.names[d.TARGET].data, data)
        self.assertIn(d.TARGET, s.maps.values())
        self.assertFalse(s.writable)
        self.assertFalse([p for p in s.names if p.endswith(('.new', '.old', '.good')) or p.startswith('/tmp_bt/')])
        s.boot()
        s.wait(100)
        self.assertIn(d.TARGET, s.maps.values())

    def stock(self):
        s = self.sim
        self.assertEqual(s.names[d.IMDB].data, STOCK)
        self.assertEqual({p for p in s.names if p != '/proc/mounts'}, {d.IMDB, d.FIRMWARE[0]})
        self.assertFalse(s.writable)

    def every_step(self, make, action, done):
        """Pull the cable at each command, with and without a power loss, then run again."""
        self.sim = make()
        self.do(action)
        steps, done_cuts = self.sim.count, 0
        done()
        for power in (False, True):
            for half in (False, True):
                for cut in range(1, steps + 1):
                    with self.subTest(cut=cut, power=power, half=half):
                        self.sim = make()
                        self.sim.cut, self.sim.half = cut, half
                        try:
                            self.do(action)
                        except Exception as error:
                            self.assertNotIsInstance(error, AssertionError)
                            done_cuts += 1
                        self.sim.cut = None
                        if power:
                            self.sim.boot()
                            self.sim.wait(100)
                        for _ in range(3):
                            try:
                                self.do(action)
                                break
                            except RuntimeError as error:
                                if 'remount,ro' in str(error):  # a deleted file is in use: needs a restart first
                                    self.sim.boot()
                                    self.sim.wait(100)
                                else:  # unplugged before the restart, the next connection starts the guard too early
                                    self.assertIn('启动守卫已把相机恢复成原厂状态', str(error))
                        done()
        self.assertGreater(done_cuts, 2 * steps)

    def test_upgrade(self):
        for profile in GUARD, WATCHDOG:
            self.sim = Sim(profile=profile)
            self.do('install')
            self.assertEqual(self.sim.boots, 2)
            self.assertIn(menu('old'), [p.read_bytes() for p in self.pc.iterdir() if p.is_file()])
            self.installed(menu('new'))

    def test_same_version(self):
        self.sim = Sim(installed=menu('new'))
        self.do('install')
        self.assertEqual(self.sim.boots, 1)
        self.assertFalse([c for c in self.sim.log if 'remount,rw' in c])

    def test_no_room(self):
        self.sim = Sim(profile=WATCHDOG, free=64)
        self.do('install')
        self.assertEqual(self.sim.boots, 3)
        self.installed(menu('new'))

    def test_no_room_with_guard(self):
        self.sim = Sim(free=64)
        with self.assertRaisesRegex(RuntimeError, '放不下.*先卸载'):
            self.do('install')
        self.sim.names.pop(d.GOOD)
        self.installed(menu('old'))
        self.do('uninstall')
        self.stock()
        self.do('install')
        self.installed(menu('new'))

    def test_new_menu_does_not_start(self):
        for free in 8000, 64:
            self.sim = Sim(profile=WATCHDOG, free=free)
            with self.assertRaisesRegex(RuntimeError, '已换回旧版'):
                self.do('install', menu('bad', starts=False))
            self.installed(menu('old'))

    def test_new_menu_is_loaded_but_blank(self):
        self.sim = Sim(profile=WATCHDOG)
        self.sim.blank = (menu('new'),)
        with self.assertRaisesRegex(RuntimeError, '已换回旧版'):
            self.do('install')
        self.installed(menu('old'))

    def test_guard_undoes_failed_start(self):
        for stock in False, True:
            self.sim = Sim(stock=stock)
            with self.assertRaisesRegex(RuntimeError, '恢复成原厂'):
                self.do('install', menu('bad', starts=False))
            self.assertEqual(self.sim.names[d.IMDB].data, STOCK)
            self.do('install')
            self.installed(menu('new'))

    def test_first_install_and_uninstall(self):
        self.sim = Sim(stock=True)
        self.do('install')
        self.assertEqual(self.sim.boots, 3)  # the first one without the quick-start image
        self.installed(menu('new'))
        self.do('uninstall')
        self.stock()

    def test_attempt_hidden_by_the_image(self):
        for hidden, action, done in (
            (menu('new'), 'install', lambda: self.installed(menu('new'))),
            (menu('bad', starts=False), 'install', lambda: self.installed(menu('new'))),
            (menu('new'), 'uninstall', self.stock),
        ):
            self.sim = Sim(image=True, installed=hidden)
            self.assertNotIn(d.TARGET, self.sim.names)
            self.do(action)
            done()

    def test_unplugged_upgrade(self):
        self.every_step(lambda: Sim(), 'install', lambda: self.installed(menu('new')))

    def test_unplugged_no_room(self):
        self.every_step(lambda: Sim(profile=WATCHDOG, free=64), 'install', lambda: self.installed(menu('new')))

    def test_unplugged_first_install(self):
        self.every_step(lambda: Sim(stock=True), 'install', lambda: self.installed(menu('new')))

    def test_unplugged_uninstall(self):
        self.every_step(lambda: Sim(), 'uninstall', self.stock)

    def test_refuses_other_cameras(self):
        for change in (
            lambda s: setattr(s, 'model', b'ILCE-7M3'),
            lambda s: s.names.update({d.FIRMWARE[0]: File(b'other firmware')}),
            lambda s: s.names.update({d.IMDB: File(b'other loader')}),
            lambda s: s.names.update({d.PROFILE: File(b'something else')}),
        ):
            self.sim = Sim(stock=True)
            change(self.sim)
            with self.assertRaisesRegex(RuntimeError, '没有改动任何东西'):
                self.do('install')
            self.assertFalse([c for c in self.sim.log if 'remount,rw' in c])
            self.assertEqual((self.sim.boots, self.sim.image), (1, True))

    def run_main(self, *words):
        with patch.object(d.sys, 'argv', ['deploy_so.py', *words]), patch.object(d.svc_direct, 'release') as release:
            try:
                return d.main(), release.call_count
            except RuntimeError as error:
                return str(error), release.call_count

    def test_command_line(self):
        so = self.pc / 'own.so'
        so.write_bytes(menu('new'))
        own = '--so', str(so), '--sha256', hashlib.sha256(menu('new')).hexdigest().upper(), '--bundle', str(self.bundle)
        self.sim = Sim(stock=True)
        self.assertEqual(self.run_main(*own), (0, 0))
        with patch.object(d, 'RELEASES', {'': ('', own[3].lower())}):
            self.assertEqual(self.run_main('--so', str(so)), (0, 0))
            self.assertIn('重新下载', self.run_main('--so', str(so), '--sha256', '0' * 64)[0])
        self.assertEqual(self.run_main('check'), (0, 1))
        with patch('builtins.input', return_value='n'):
            self.assertEqual(self.run_main('install', *own), (2, 1))
        self.assertFalse([c for c in self.sim.log if 'remount,rw' in c])
        self.assertEqual(self.run_main('install', '--yes', *own), (0, 1))
        self.installed(menu('new'))
        for uptime, record, text in (300, True, '正在运行'), (300, False, '没有运行'), (40, False, '还在启动'):
            self.sim.boot()
            self.sim.clock = uptime
            if not record:
                self.sim.names.pop(READY)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(self.run_main('check'), (0, 1))
            self.assertIn('菜单' + text, out.getvalue())
        with patch.object(d.svc_direct, 'connect', side_effect=RuntimeError('no camera')):
            message, released = self.run_main('check')
        self.assertIn('no camera', message)
        self.assertEqual(released, 1)

    def test_connect(self):
        class Session:
            closed = 0

            def __init__(self, broken):
                self.broken = broken

            def term_on(self):
                if self.broken:
                    raise OSError('busy')

            def close(self):
                Session.closed += 1

        usb = SimpleNamespace(VID_MSC=1, PID_MSC=2, VID_SVC=1, PID_SVC=3)
        real_connect, clock = CONNECT, [0.0]
        with patch.dict(d.sys.modules, senser_session=usb), patch.object(d.time, 'time', lambda: clock[0]), \
                patch.object(d.time, 'sleep', lambda s: clock.__setitem__(0, clock[0] + s)):
            usb.present_instances = lambda vid, pid: ['x'] if pid == 2 and clock[0] > 40 else []
            good, sessions = Session(False), [Session(True), OSError('no service mode')]
            with patch.object(d.svc_direct, 'open_direct_session', side_effect=sessions + [good]):
                self.assertIs(real_connect(), good)
            self.assertEqual(Session.closed, 1)
            clock[0], usb.present_instances = 0.0, lambda vid, pid: []
            with self.assertRaisesRegex(RuntimeError, '连不上相机'):
                real_connect()

    def test_file_check(self):
        so = self.pc / d.MENU
        so.write_bytes(b'x')
        with self.assertRaisesRegex(RuntimeError, '重新下载'):
            d.check_file(so, {digest for _, digest in d.RELEASES.values()} | {None})
        d.check_file(so, {hashlib.sha256(b'x').hexdigest()})


if __name__ == '__main__':
    unittest.main()
