"""tools/first_install.py 离线单测（模拟 USB 会话，不碰相机）。"""
import hashlib
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import first_install


class FakeSession:
    def __init__(self, files_bytes):
        self.files = dict(files_bytes)
        self.cmds = []
        self.pushed = {}
        self.term = False

    def term_on(self):
        self.term = True

    def term_off(self):
        self.term = False

    def push(self, local, remote):
        data = Path(local).read_bytes()
        self.pushed[remote] = data
        return len(data)

    def run(self, cmd, timeout=30.0, force=True):
        self.cmds.append(cmd)
        if 'busybox sha1sum ' in cmd:
            target = cmd.split('busybox sha1sum ')[1].split(')')[0].strip()
            # 从已推文件或已 mv 文件查找哈希
            if target.endswith('.new'):
                base = target[:-4]
                name = Path(base).name
                if name in self.files:
                    return f'{hashlib.sha1(self.files[name]).hexdigest()}  {target}\nR3_OK'
            name = Path(target).name
            if name in self.files:
                return f'{hashlib.sha1(self.files[name]).hexdigest()}  {target}\nR3_OK'
            return 'MISSING'
        return 'R3_OK'


class TestFirstInstall(unittest.TestCase):
    def test_collect_and_install_full_bundle(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            samples = {
                'liba7r_menu_product_v21.so': b'MENU' * 20,
                'liba7r_startup_full_v14.so': b'START' * 10,
                'libIMDB.so': b'IMDB' * 10,
                'a7r-boot-guard-v21.elf': b'GUARD' * 10,
                'profile': b'echo hi\n',
            }
            sums = []
            for k, v in samples.items():
                (d / k).write_bytes(v)
                sums.append(f'{hashlib.sha256(v).hexdigest()}  {k}')
            (d / 'SHA256SUMS.txt').write_text('\n'.join(sums) + '\n', encoding='utf-8')

            plan, prof = first_install.collect_plan(d)
            self.assertEqual(len(plan), 4)
            # 确保 libIMDB.so 排在最后切换
            self.assertEqual(plan[-1][1], '/usr/lib/libIMDB.so')
            self.assertIsNotNone(prof)

            sess = FakeSession(samples)
            first_install.install_to_camera(sess, plan, prof, reboot=False, log=lambda *_: None)
            self.assertTrue(sess.term)
            self.assertTrue(any('libIMDB.so.orig' in c for c in sess.cmds))
            self.assertTrue(any('mount -o remount,ro /usr' in c for c in sess.cmds))
            self.assertTrue(any('a7r_menu_ok' in c for c in sess.cmds))

    def test_bad_checksum_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / 'liba7r_menu_product_v21.so').write_bytes(b'ABC')
            (d / 'SHA256SUMS.txt').write_text('0' * 64 + '  liba7r_menu_product_v21.so\n', encoding='utf-8')
            with self.assertRaises(RuntimeError):
                first_install.collect_plan(d)


if __name__ == '__main__':
    unittest.main()
