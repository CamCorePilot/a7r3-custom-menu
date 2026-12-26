"""v1.0.1. Upgrade only. No generic shell, arbitrary file or destination options."""
import argparse
import hashlib
import re
import secrets
import sys
from pathlib import Path

NAME = 'liba7r_menu_product_v21.so'
TARGET = '/usr/lib/' + NAME
SHA256 = 'd7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc'
SHA1 = 'fb49f26001e1dd6a72317653d84a3275d2f762be'
KNOWN = {SHA1, '91a8826d273274cae7026530df0ee67ce2b0b45b', '0a8c7a76541cdfc7d7b5799967c66f8eb52b498a'}
BASE = {
    '/usr/lib/viewUnified2.so': 'cae770945c333793cd773d0a017eac7c9871bf1f',
    '/usr/lib/libIMDB.so': 'ce0c6e73f86c7e48498bde8885a21e48ca400352',
    '/usr/bin/a7r-boot-guard-v21.elf': '5488976ccb1e8dc6bbce8d367be74faa66d17d81',
}


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def validate(path):
    data = path.read_bytes()
    require(len(data) == 220844 and hashlib.sha256(data).hexdigest() == SHA256,
            'Wrong release file. No device access.')


class Camera:
    def __init__(self, session):
        self.session = session

    def sh(self, cmd):
        # Terminal completion alone does not convey the exit code.
        text = self.session.run('(' + cmd + ') && echo R3_SUCCESS', timeout=40, force=True)
        lines = text.splitlines()
        require(lines and lines[-1] == 'R3_SUCCESS', 'Command failed: ' + cmd)
        return '\n'.join(lines[:-1])

    def digest(self, path):
        self.sh('test -f ' + path + ' && test ! -L ' + path)
        fields = self.sh('busybox sha1sum ' + path).split()
        require(len(fields) == 2 and fields[1] == path and re.fullmatch('[0-9a-f]{40}', fields[0]),
                'Invalid digest: ' + path)
        return fields[0]

    def mount(self, path, mode):
        rows = [x.split() for x in self.sh('cat /proc/mounts').splitlines()]
        matches = [x for x in rows if len(x) >= 4 and x[1] == path]
        require(len(matches) == 1, 'Missing or stacked mount: ' + path)
        dev, _, fs, options = matches[0][:4]
        opts = options.split(',')
        require(mode in opts and not {'ro','rw'} <= set(opts), 'Wrong mount mode: ' + path)
        if path == '/usr':
            require(dev == '/dev/nflasha15' and fs == 'ext2', 'Unexpected /usr')
        else:
            require(fs == 'tmpfs', 'Staging must be tmpfs')

    def preflight(self):
        self.mount('/usr', 'ro')
        for path, expected in BASE.items():
            require(self.digest(path) == expected, 'Unverified firmware or loader: ' + path)
        for name in ('liba7r_startup_full_v14.so', 'liba7r_full_exit_bridge_v14.so',
                     'liba7r_touch_full_runtime_v7.so', 'a7r_touch_boot_v1.bin'):
            self.sh('test -s /usr/lib/' + name)
        backup = self.digest(TARGET + '.good')
        current = self.digest(TARGET)
        require(backup in KNOWN and current in KNOWN, 'Unknown backup or installed version')
        print('Current:', current, 'Backup:', backup)
        return current, backup

    def battery(self):
        # Standard Linux interface only. Unsupported layouts must stop here.
        root = '/sys/class/power_supply/battery/'
        require(self.sh('cat ' + root + 'type') == 'Battery', 'Unknown battery source')
        value = self.sh('cat ' + root + 'capacity')
        require(re.fullmatch('[0-9]{1,3}', value) and 50 <= int(value) <= 100,
                'Battery below 50% or invalid')

    def restore_ro(self):
        try:
            self.sh('sync')
        finally:
            self.sh('mount -o remount,ro /usr')
            self.mount('/usr', 'ro')

    def upgrade(self, path, current, backup):
        self.battery()
        self.sh('busybox grep -q " /tmp_bt " /proc/mounts || mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
        self.mount('/tmp_bt', 'rw')
        stage = '/tmp_bt/r3_' + secrets.token_hex(6)
        new = TARGET + '.new'
        self.sh('test ! -e ' + new + ' && test ! -L ' + new)
        try:
            require(self.session.push(str(path), stage) == 220844, 'Short upload')
            require(self.digest(stage) == SHA1, 'Upload mismatch')
            require(self.preflight() == (current, backup), 'Device state changed')
            self.battery()
            try:
                self.sh('mount -o remount,rw /usr')
                self.mount('/usr', 'rw')
                self.sh('cp ' + stage + ' ' + new)
                self.sh('chmod 0555 ' + new)
                require(self.digest(new) == SHA1, 'Staged hash mismatch')
                self.sh('sync')
                self.sh('mv ' + new + ' ' + TARGET)
                require(self.digest(TARGET) == SHA1, 'Post-rename mismatch')
                require(self.digest(TARGET + '.good') == backup, 'Backup changed')
            except BaseException:
                try:
                    self.sh('rm -f ' + new)
                finally:
                    self.restore_ro()
                raise
            self.restore_ro()
        finally:
            self.sh('rm -f ' + stage)
        # Existing boot guard and menu own the startup marker. Never forge health.
        print('STAGED ONLY. No automatic reboot. Verify after a normal restart.')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('file', type=Path)
    parser.add_argument('--direct', action='store_true', required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--upgrade', action='store_true')
    mode.add_argument('--health', action='store_true')
    args = parser.parse_args()
    validate(args.file)
    sys.path.insert(0, str(Path(__file__).resolve().parent / "Sony-PMCA-RE"))
    import svc_direct
    session = svc_direct.open_direct_session()
    try:
        session.term_on()
        camera = Camera(session)
        cur, good = camera.preflight()
        if args.upgrade and cur != SHA1:
            camera.upgrade(args.file, cur, good)
            return 3
        require(cur == SHA1, 'DIFFERENT')
        if args.health:
            require(camera.sh('cat /tmp/a7r_menu_ok') == 'ok', 'No menu heartbeat')
            camera.sh("busybox grep -hF ' " + TARGET + "' /proc/[0-9]*/maps | busybox grep -q 'so$'")
            print('Startup marker and mapping present. Verify menu manually.')
        print('MATCH')
        return 0
    finally:
        try:
            session.term_off()
        finally:
            session.close(leave_service_mode=True)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as exc:
        sys.exit('STOP: %s. State unconfirmed. Do not force reboot.' % exc)
