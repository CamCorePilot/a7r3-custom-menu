"""Install, upgrade, check or remove the menu on a Sony A7R III (ILCE-7RM3, firmware 3.10) over USB.

  python tools/deploy_so.py [check | install | uninstall] [--so FILE] [--sha256 HEX] [--bundle DIR] [--yes]

Without an action only the menu file is checked. `install` looks at the camera and does what is missing:
a first installation, an upgrade, or the rest of an interrupted run. It restarts the camera itself.
"""
import argparse
import hashlib
import re
import sys
import tempfile
import time
import traceback
from contextlib import contextmanager
from pathlib import Path

import svc_direct
from build_imdb import transform_imdb

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / 'backup'
LOG = BACKUP / 'install.log'
MENU = 'liba7r_menu_product_v21.so'
RELEASES = {  # SHA-1 (all the camera can compute): version, SHA-256
    'fb49f26001e1dd6a72317653d84a3275d2f762be': ('v1.0.0 - v1.1.0', 'd7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc'),
    '1255f2255d49a8b6cc33c9fb2df74d0135ae1329': ('v1.2.0 - v1.2.1', '92143695eb72fe8a6867c13fe4b0def2afd205484ff606ebd2b99777fb922f58'),
}
TARGET = '/usr/lib/' + MENU
GOOD, OLD = TARGET + '.good', TARGET + '.old'
IMDB = '/usr/lib/libIMDB.so'  # Sony's list of modules; ours is Sony's file plus one entry
STOCK, EXTENDED = 'b0de30221a0140620cd2be4961f7f1bd5055428c', 'ce0c6e73f86c7e48498bde8885a21e48ca400352'
STANDBY = '/usr/lib/libIMDB.a7r-stock-a7b3c5d9e1f2040618283a4c5e6f7081.so'  # both names are fixed in the guard
RETIRED = '/usr/lib/libIMDB.a7r-retired-a7b3c5d9e1f2040618283a4c5e6f7081.so'
MODEL = 0x003e0005  # setting with the model name; all files in /usr are the same in the A7 III
FIRMWARE = ('/usr/lib/viewUnified2.so', 'cae770945c333793cd773d0a017eac7c9871bf1f')  # 3.10
PROFILE = '/etc/profile'  # runs before Sony's software; starts the guard
JOURNAL, RECORD = '/tmp/a7r3-startup-full-v14', '/tmp/a7r-a7b3c5d9e1f2040618283a4c5e6f7081-entry.bin'  # /tmp is kept over restarts
IMAGE = 'busybox dd if=/dev/nflasha5 bs=4 count=1 2>/dev/null | busybox grep -q WBI1'  # is Sony's quick-start image valid?
GUARD_WAIT = 75  # s after power on; without a menu after 60 the guard restores Sony's file and restarts
PARTS = (  # name, folder on the camera, mode (/etc is FAT and has none), SHA-256. They check each other: never mix builds.
    ('liba7r_startup_full_v14.so', '/usr/lib/', '0555', '9f1fd6d9cad2e85e77ec9b6316f4f016cf736cd1e706feecf22d7ac4a3574261'),
    ('liba7r_full_exit_bridge_v14.so', '/usr/lib/', '0555', '3a47c1a829ee1abd6a23d70bb087005541a8b8951c3e9b3fae998f956206842e'),
    ('liba7r_capture_fresh_v12.so', '/usr/lib/', '0555', '522c845571dff5c164e4c243e690bd2f4f89b5ad0d543ffeebc6cb7531ed7405'),
    ('liba7r_exposure_observer_v2.so', '/usr/lib/', '0555', '477000221e381c973527b7d88f0a02aa0af95698d01ae04436a77a0419d0846a'),
    ('liba7r_sd_refresh_runtime_v2.so', '/usr/lib/', '0555', '5de9dd21c031e1faefe0f64b270bb1bca5cde82e7f2ae84d38f47ebc6fbe56f8'),
    ('liba7r_sd_refresh_review.so', '/usr/lib/', '0555', '474851b128a30295c829f559c68c570649fec5cd93bbe530ff203f37eb48772f'),
    ('liba7r_touch_full_runtime_v7.so', '/usr/lib/', '0555', 'f267b29797a89634d68e03b3a8bfcd1a85c833550150498f2747a56f7a48198b'),
    ('a7r_touch_boot_v1.bin', '/usr/lib/', '0444', '23ffe9d09c9854b5c28073a2ad94edb02e6ee26b6d94da3375d9efee602adf00'),
    ('a7r-boot-guard-v21.elf', '/usr/bin/', '0555', '11a10fc6d7e63211ac89ebadc97b735ee88e611b0f09fe2ed2119f9bb750e9f8'),
    ('profile', '/etc/', None, '9c67e9bae493c5dbca092decb23b307b67ca5ea2f15210633b645a71ebec1570'),
)


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def sha1(path):
    return hashlib.sha1(path.read_bytes()).hexdigest()


def check_file(path, allowed):
    """Only known files go into the camera."""
    require(path.is_file(), '找不到文件：%s' % path)
    require(hashlib.sha256(path.read_bytes()).hexdigest() in allowed, '文件不完整或版本不对，请重新下载：%s' % path)


def version(digest):
    return RELEASES[digest][0] if digest in RELEASES else '自己编译的版本（SHA-1 %s）' % digest[:8]


def say(text):
    print('  ' + text, flush=True)


class Camera:
    def __init__(self):
        self.session = svc_direct.connect()

    def close(self):
        session, self.session = self.session, None
        if session:
            try:
                session.term_off()
            except Exception:  # already gone after a restart
                pass
            session.close(leave_service_mode=True)

    def sh(self, cmd):
        # Terminal completion alone does not convey the exit code.
        text = self.session.run('(' + cmd + ') && echo R3_SUCCESS', timeout=40, force=True)
        with LOG.open('a', encoding='utf-8') as log:
            log.write('%s $ %s\n%s\n' % (time.strftime('%m-%d %H:%M:%S'), cmd, text))
        lines = text.splitlines()
        require(lines and lines[-1] == 'R3_SUCCESS', '相机命令失败：%s：%s' % (cmd, text[:200]))
        return '\n'.join(lines[:-1])

    def yes(self, test):
        return self.sh('if %s 2>/dev/null; then echo yes; else echo no; fi' % test) == 'yes'

    def digest(self, path):
        """SHA-1 of a file on the camera, None when there is none."""
        out = self.sh('busybox sha1sum %s 2>/dev/null; true' % path).split()
        require(not out or out[1:] == [path] and re.fullmatch('[0-9a-f]{40}', out[0]), '读不到校验值：' + path)
        return out[0] if out else None

    def used(self, path):
        return bool(self.sh("busybox grep -l ' %s$' /proc/[0-9]*/maps; true" % path))

    def uptime(self):
        return float(self.sh('cat /proc/uptime').split()[0])

    def boot(self):
        return self.sh('cat /proc/sys/kernel/random/boot_id')

    def guarded(self):
        return self.yes('busybox grep -q a7r-boot-guard ' + PROFILE)

    def state(self):
        """'stock' or 'installed'. Stops on anything else."""
        model = self.session.bkr(MODEL).rstrip(b'\0').decode('latin1')
        require(model == 'ILCE-7RM3', '只支持 A7R III（ILCE-7RM3），这台是 %s。没有改动任何东西' % model)
        require(self.digest(FIRMWARE[0]) == FIRMWARE[1], '只支持固件 3.10。没有改动任何东西')
        self.sh('mount -o remount,ro /usr')  # still writable after an interrupted run
        loader = self.digest(IMDB)
        require(loader in (STOCK, EXTENDED), '相机里的 libIMDB.so 不是已知版本。没有改动任何东西')
        return 'stock' if loader == STOCK else 'installed'

    @contextmanager
    def writable(self):
        self.sh('mount -o remount,rw /usr')
        try:
            yield
        finally:
            self.sh('sync')
            self.sh('mount -o remount,ro /usr')

    def put(self, local, path, mode='0555', owner='0:0'):
        """Write PATH.new and read it back. False when there is no room for it."""
        new, tmp = path + '.new', '/tmp_bt/a7r_install'
        if not self.yes('busybox grep -q /tmp_bt /proc/mounts'):  # Sony mounts it only for Bluetooth
            self.sh('mount -t tmpfs -o size=1024k tmpfs /tmp_bt')
        self.sh('rm -f ' + tmp)
        try:
            self.session.push(str(local), tmp)
            require(self.digest(tmp) == sha1(local), '上传出错：' + path)
            if not self.yes('cp %s %s' % (tmp, new)):
                self.sh('rm -f ' + new)
                return False
            if mode:
                self.sh('chmod %s %s' % (mode, new))
                self.sh('busybox chown %s %s' % (owner, new))
            self.sh('sync')
            require(self.digest(new) == sha1(local), '写入出错：' + path)
            return True
        finally:
            self.sh('rm -f ' + tmp)

    def swap(self, path):
        self.sh('mv -f %s.new %s' % (path, path))
        self.sh('sync')

    def save(self, path):
        """Keep a copy of a file from the camera on the PC."""
        digest = self.digest(path)
        copy = BACKUP / ('%s_%s' % (digest[:12], path.rsplit('/', 1)[1]))
        if not (copy.exists() and sha1(copy) == digest):
            copy.unlink(missing_ok=True)
            self.session.pull(path, str(copy))
            require(sha1(copy) == digest, '备份出错：' + path)
            say('已备份到电脑：%s' % copy)
        return copy

    def settle(self):
        """Wait for the guard's verdict on this start. It takes an earlier restart for a crash."""
        while self.guarded() and self.yes('test -e ' + JOURNAL):  # no folder yet: it has not run in this start
            wait = GUARD_WAIT - self.uptime()
            if wait <= 0:
                break
            self.close()  # the guard may restart the camera meanwhile; a new connection starts it if it is not running
            time.sleep(wait)
            self.session = svc_direct.connect()

    def restart(self, first=''):
        self.settle()
        before = self.boot()
        say('正在重启相机，不要拔线…')
        try:
            self.session.run(first + 'sync; reboot', timeout=6, force=True)
        except Exception:  # the connection breaks here
            pass
        for _ in range(6):
            self.close()
            time.sleep(5)
            self.session = svc_direct.connect()
            if self.boot() != before:
                return
        raise RuntimeError('相机没有重启')

    def drop_image(self):
        """Sony starts the camera from a memory image that has the factory /usr in it: nothing installed would ever show up."""
        if self.yes(IMAGE):
            say('先停用索尼的快速开机映像，不然重启后又会变回原样')
            self.restart('echo 1 > /sys/power/image_drop; ')  # before the first write: until then the old /usr is still in memory
            require(not self.yes(IMAGE), '快速开机映像停用不了，菜单没有装上')
            self.settle()

    def started(self):
        """Is the menu loaded, and does the start record carry this start's id? Without the record it stays blank."""
        record = self.sh('busybox dd if=%s/ready.bin bs=1 skip=48 count=36 2>/dev/null; echo' % JOURNAL)
        return self.used(TARGET) and record == self.boot()

    def running(self):
        """Did the menu start? Gives a camera that was just switched on the time to do it."""
        self.settle()
        while not self.started() and self.uptime() < 60:
            time.sleep(3)
        require(self.state() == 'installed', '菜单没有启动，启动守卫已把相机恢复成原厂状态')
        return self.started()

    def check_parts(self, bundle):
        require(bundle.is_dir(), '这台相机还没装过，首次安装需要组件文件夹：%s。没有改动任何东西' % bundle)
        for name, _, _, digest in PARTS:
            check_file(bundle / name, {digest})
        require(self.digest(PROFILE) in (None, sha1(bundle / 'profile')), '相机里已有别的启动脚本 /etc/profile。没有改动任何东西')

    def first_install(self, so, bundle):
        stock = self.save(IMDB)
        with tempfile.TemporaryDirectory() as folder, self.writable():
            extended = Path(folder) / 'libIMDB.so'  # made from this camera's own file; Sony's is never shipped
            extended.write_bytes(transform_imdb(stock.read_bytes())[0])
            for name, where, mode, _ in ((MENU, '/usr/lib/', '0555', None),) + PARTS:
                say('写入 ' + where + name)
                require(self.put(so if name == MENU else bundle / name, where + name, mode), '相机空间不足')
                self.swap(where + name)
            self.sh('rm -rf ' + JOURNAL)  # after a failed start the guard would undo this one at once
            self.sh('rm -f ' + STANDBY)
            self.sh('busybox ln %s %s' % (IMDB, STANDBY))
            require(self.put(extended, IMDB, owner='57285:1000'), '相机空间不足')
            self.swap(IMDB)  # up to here the camera starts as Sony made it
        self.restart()
        require(self.running(), '菜单没有启动')

    def replace(self, so, have):
        """One step towards the new file; a restart must follow."""
        if have is None and self.used(OLD):  # interrupted before the restart
            return
        with self.writable():
            if have is None:
                self.sh('rm -f %s %s' % (OLD, GOOD))
            else:  # the kernel refuses read-only while a file without a name is in use
                self.sh('rm -f ' + GOOD)
                self.sh('busybox ln %s %s' % (TARGET, GOOD))
            say('写入 ' + TARGET)
            if self.put(so, TARGET):
                self.swap(TARGET)
                return
            # the guard does not accept a start without menu
            require(have and not self.guarded(), '相机里放不下新旧两份菜单。没有改动菜单，请先卸载（-Uninstall），再装一次')
            say('放不下新旧两份：先移走旧版，多重启一次')
            self.sh('mv -f %s %s' % (TARGET, OLD))
            self.sh('rm -f ' + GOOD)

    def bring(self, so):
        """Put `so` in place and start it, from whatever state. False when it does not start."""
        for left in (2, 1, 0):
            have = self.digest(TARGET)
            if have != sha1(so):
                self.replace(so, have)
            elif self.running():
                return True
            if left:
                self.restart()
        return False

    def install(self, so, bundle):
        started = True
        if self.state() == 'stock':
            self.check_parts(bundle)
        self.drop_image()
        if self.state() == 'stock':  # not if the image was hiding an earlier attempt
            self.first_install(so, bundle)
        else:
            old = self.save(TARGET) if self.digest(TARGET) not in (None, sha1(so)) else None
            started = self.bring(so)
            require(started or old and self.bring(old), '新版没有启动')
        if self.sh('ls %s %s 2>/dev/null; true' % (GOOD, OLD)):
            with self.writable():
                self.sh('rm -f %s %s' % (GOOD, OLD))
        require(started, '新版没有启动，已换回旧版')

    def uninstall(self):
        self.drop_image()
        if self.state() == 'installed':
            copies = (STANDBY, '/usr/lib/libIMDB.a7r-factory.so', IMDB + '.orig')  # the last two: older setups
            source = next((path for path in copies if self.digest(path) == STOCK), None)
            require(source, '相机里没有原厂 libIMDB.so 的备份。没有改动任何东西')
            if self.yes('busybox grep -q a7r ' + PROFILE):
                self.sh('rm -f ' + PROFILE)
            with self.writable():
                self.sh('rm -f ' + RETIRED)
                self.sh('busybox ln %s %s' % (IMDB, RETIRED))
                self.sh('chmod 0555 ' + source)
                self.sh('busybox chown 57285:1000 ' + source)
                self.sh('mv -f %s %s' % (source, IMDB))
            self.restart()
            require(self.state() == 'stock', '没有恢复成原厂 libIMDB.so')
        say('删除菜单文件')
        with self.writable():
            for path in [where + name for name, where, mode, _ in PARTS if mode] + [TARGET, GOOD, OLD, STANDBY, RETIRED]:
                self.sh('rm -f %s %s.new' % (path, path))
        self.sh('rm -rf %s %s /tmp/guard_trace /tmp/a7r_menu_ok /tmp/a7r_trace.txt' % (JOURNAL, RECORD))
        self.sh('sync')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', nargs='?', choices=('check', 'install', 'uninstall'))
    parser.add_argument('--so', type=Path, default=ROOT / MENU, help='menu file')
    parser.add_argument('--sha256', type=str.lower, help='accept only the file with this SHA-256, for example your own build')
    parser.add_argument('--bundle', type=Path, default=ROOT / 'bundle', help='folder with the parts for a first installation')
    parser.add_argument('--yes', action='store_true', help='do not ask')
    args = parser.parse_args()
    if args.action in (None, 'install'):
        check_file(args.so, {args.sha256} if args.sha256 else {digest for _, digest in RELEASES.values()})
        print('菜单文件校验通过：%s' % version(sha1(args.so)))
    if not args.action:
        return 0
    print('正在连接相机。请确认：\n  1. 相机已开机，用数据线直接连电脑\n  2. 相机菜单里 USB连接 = 海量存储器\n'
          '  3. 装过本菜单的，胶片先选回“原厂”\nWindows 弹出权限窗口时点“是”。', flush=True)
    BACKUP.mkdir(exist_ok=True)
    camera = None
    try:
        camera = Camera()
        state, have = camera.state(), camera.digest(TARGET)
        print('相机：A7R III，固件 3.10，' + (
            '没有装过菜单（原厂状态）' if state == 'stock' else '菜单文件缺失' if have is None else
            '已装 %s，菜单%s' % (version(have), '正在运行' if camera.started() else '没有运行' if camera.uptime() > 60 else '还在启动')), flush=True)
        if args.action == 'check':
            return 0
        if not args.yes and input('接下来约 3 到 5 分钟，相机会自动重启，不要拔线。电量在一半以上就输入 y 开始：').strip().lower() != 'y':
            print('已取消，没有改动任何东西。')
            return 2
        if args.action == 'install':
            camera.install(args.so, args.bundle)
            print('安装完成，菜单已启动。', flush=True)
        else:
            camera.uninstall()
            print('已恢复原厂状态。', flush=True)
    except Exception as error:
        with LOG.open('a', encoding='utf-8') as log:
            log.write(traceback.format_exc())
        again = '' if '没有改动' in str(error) else '可以直接再运行一次，会从中断的地方继续。'
        raise RuntimeError('%s\n%s记录在 %s' % (error, again, LOG))
    finally:
        if camera:
            camera.close()
        svc_direct.release()
    print('可以拔线了。')
    return 0


if __name__ == '__main__':
    try:
        code = main()
    except Exception as error:
        print('没有完成：%s' % error, file=sys.stderr)
        code = 1
    sys.exit(code)
