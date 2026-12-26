"""原厂 Sony A7R III (ILCE-7RM3, FW 3.10) USB 首次安装工具。

用法（Windows，需已安装 pycryptodome、tools/Sony-PMCA-RE、tools/pmca-reloaded/pmca-console.exe）：
  .venv/Scripts/python.exe tools/first_install.py --bundle <组件目录> [--no-reboot]

组件目录中至少需包含 liba7r_menu_product_v21.so；若包含引导组件则一并按原子方式部署：
  - libIMDB.so（会自动备份原厂 /usr/lib/libIMDB.so 为 libIMDB.so.orig，仅首次）
  - liba7r_startup_full_v14.so
  - liba7r_full_exit_bridge_v14.so
  - liba7r_capture_fresh_v12.so
  - liba7r_exposure_observer_v2.so
  - liba7r_sd_refresh_runtime_v2.so
  - liba7r_sd_refresh_review.so
  - liba7r_touch_full_runtime_v7.so
  - a7r_touch_boot_v1.bin
  - a7r-boot-guard-v21.elf（安装到 /usr/bin/）
  - profile（安装到 /setting/profile，若原有则先备份为 profile.orig）
  - SHA256SUMS.txt（可选；存在时逐文件校验 SHA-256）

设计原则：不搞复杂电量/跨版本/多地区拦截，仅保留防止半写入变砖的最低底线：
上传到 /tmp_bt -> cp *.new -> chmod -> sha1sum 核对 -> sync -> 原子 mv -> remount ro。
"""
import argparse
import hashlib
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV_PY = ROOT / '.venv' / 'Scripts' / 'python.exe'

# (本地文件名, 机内目标路径, 权限)
KNOWN_FILES = [
    ('liba7r_startup_full_v14.so', '/usr/lib/liba7r_startup_full_v14.so', '0555'),
    ('liba7r_menu_product_v21.so', '/usr/lib/liba7r_menu_product_v21.so', '0555'),
    ('liba7r_full_exit_bridge_v14.so', '/usr/lib/liba7r_full_exit_bridge_v14.so', '0555'),
    ('liba7r_capture_fresh_v12.so', '/usr/lib/liba7r_capture_fresh_v12.so', '0555'),
    ('liba7r_exposure_observer_v2.so', '/usr/lib/liba7r_exposure_observer_v2.so', '0555'),
    ('liba7r_sd_refresh_runtime_v2.so', '/usr/lib/liba7r_sd_refresh_runtime_v2.so', '0555'),
    ('liba7r_sd_refresh_review.so', '/usr/lib/liba7r_sd_refresh_review.so', '0555'),
    ('liba7r_touch_full_runtime_v7.so', '/usr/lib/liba7r_touch_full_runtime_v7.so', '0555'),
    ('a7r_touch_boot_v1.bin', '/usr/lib/a7r_touch_boot_v1.bin', '0444'),
    ('a7r-boot-guard-v21.elf', '/usr/bin/a7r-boot-guard-v21.elf', '0555'),
    # libIMDB.so 放最后切换，确保其它依赖库与守卫均已就绪校验通过
    ('libIMDB.so', '/usr/lib/libIMDB.so', '0555'),
]


def load_checksums(bundle: Path):
    """读取可选的 SHA256SUMS.txt，若存在则返回 {filename: sha256_hex}。"""
    sums_path = bundle / 'SHA256SUMS.txt'
    if not sums_path.is_file():
        return {}
    out = {}
    for line in sums_path.read_text(encoding='utf-8-sig').splitlines():
        s = line.strip()
        if not s or s.startswith('#'):
            continue
        m = re.fullmatch(r'([0-9a-fA-F]{64})\s+\*?([^\s/\\]+)', s)
        if not m:
            raise RuntimeError(f'SHA256SUMS.txt 格式错误: {line}')
        out[m.group(2)] = m.group(1).lower()
    return out


def collect_plan(bundle: Path):
    """扫描组件目录，生成待安装列表 [(local_path, remote_path, mode, sha1, sha256)]。"""
    if not bundle.is_dir():
        raise RuntimeError(f'组件目录不存在: {bundle}')
    expected = load_checksums(bundle)
    plan = []
    for name, remote, mode in KNOWN_FILES:
        p = bundle / name
        if not p.is_file():
            continue
        data = p.read_bytes()
        sha256 = hashlib.sha256(data).hexdigest()
        if name in expected and sha256 != expected[name]:
            raise RuntimeError(f'SHA-256 校验失败: {name} (实际 {sha256}, 期望 {expected[name]})')
        plan.append((p, remote, mode, hashlib.sha1(data).hexdigest(), sha256))
    if not any(p.name == 'liba7r_menu_product_v21.so' for p, *_ in plan):
        raise RuntimeError('组件目录中缺少必需的 liba7r_menu_product_v21.so')
    profile = bundle / 'profile'
    profile_info = None
    if profile.is_file():
        data = profile.read_bytes()
        sha256 = hashlib.sha256(data).hexdigest()
        if 'profile' in expected and sha256 != expected['profile']:
            raise RuntimeError(f'SHA-256 校验失败: profile (实际 {sha256}, 期望 {expected["profile"]})')
        profile_info = (profile, '/setting/profile', '0755', hashlib.sha1(data).hexdigest(), sha256)
    return plan, profile_info


def _sh(session, cmd, timeout=30.0):
    out = session.run(f'({cmd}) && echo R3_OK', timeout=timeout, force=True)
    lines = out.strip().splitlines()
    if not lines or lines[-1].strip() != 'R3_OK':
        raise RuntimeError(f'命令失败: {cmd} -> {out.strip()[:200]}')
    return '\n'.join(lines[:-1]).strip()


def _sha1(session, path):
    out = _sh(session, f'busybox sha1sum {path}')
    parts = out.split()
    if len(parts) < 1 or not re.fullmatch(r'[0-9a-f]{40}', parts[0]):
        raise RuntimeError(f'无法读取 SHA-1: {path} -> {out}')
    return parts[0]


def install_to_camera(session, plan, profile_info, reboot=True, log=print):
    """在已建立的 Senser 服务模式会话上执行首次安装（原子替换 + 备份原厂 libIMDB.so）。"""
    session.term_on()
    time.sleep(0.3)
    # 1) 确保 /tmp_bt 临时内存盘可用，并将 /usr 切为 rw
    _sh(session, 'busybox grep -q " /tmp_bt " /proc/mounts || mount -t tmpfs -o size=8m,mode=0755 tmpfs /tmp_bt')
    _sh(session, 'mount -o remount,rw /usr')
    try:
        # 2) 若本次包含 libIMDB.so 且机内尚未备份原厂文件，先备份一次 libIMDB.so.orig
        if any(r == '/usr/lib/libIMDB.so' for _, r, *_ in plan):
            _sh(session, 'test -f /usr/lib/libIMDB.so.orig || cp /usr/lib/libIMDB.so /usr/lib/libIMDB.so.orig')
            log('  [backup] /usr/lib/libIMDB.so.orig ready')

        # 3) 逐文件推送到 /tmp_bt -> cp .new -> chmod -> sha1 核对 -> sync -> 原子 mv
        for local_path, remote_path, mode, want_sha1, _ in plan:
            stage = f'/tmp_bt/fi_{local_path.name}'
            new_path = remote_path + '.new'
            n = session.push(str(local_path), stage)
            if n != local_path.stat().st_size:
                raise RuntimeError(f'上传字节数不符: {local_path.name} ({n})')
            _sh(session, f'rm -f {new_path} && cp {stage} {new_path} && chmod {mode} {new_path}')
            got = _sha1(session, new_path)
            if got != want_sha1:
                _sh(session, f'rm -f {new_path} {stage}')
                raise RuntimeError(f'SHA-1 校验失败: {new_path} (got={got}, want={want_sha1})')
            _sh(session, f'sync && mv {new_path} {remote_path} && sync')
            got_final = _sha1(session, remote_path)
            if got_final != want_sha1:
                raise RuntimeError(f'替换后 SHA-1 不符: {remote_path} (got={got_final}, want={want_sha1})')
            _sh(session, f'rm -f {stage}')
            log(f'  [ok] {remote_path} ({want_sha1[:10]})')

        # 4) 同步菜单 .good 回滚副本（仅当尚未存在时）
        menu_entry = next(x for x in plan if x[1] == '/usr/lib/liba7r_menu_product_v21.so')
        _sh(session, 'test -f /usr/lib/liba7r_menu_product_v21.so.good || (cp /usr/lib/liba7r_menu_product_v21.so /usr/lib/liba7r_menu_product_v21.so.good && chmod 0555 /usr/lib/liba7r_menu_product_v21.so.good && sync)')
        log(f'  [backup] liba7r_menu_product_v21.so.good ready ({menu_entry[3][:10]})')

        # 5) 写入启动 profile（若本次包提供）
        if profile_info is not None:
            local_p, remote_p, mode, want_sha1, _ = profile_info
            stage = '/tmp_bt/fi_profile'
            new_p = remote_p + '.new'
            session.push(str(local_p), stage)
            _sh(session, f'test ! -f {remote_p} || test -f {remote_p}.orig || cp {remote_p} {remote_p}.orig')
            _sh(session, f'rm -f {new_p} && cp {stage} {new_p} && chmod {mode} {new_p}')
            got = _sha1(session, new_p)
            if got != want_sha1:
                _sh(session, f'rm -f {new_p} {stage}')
                raise RuntimeError(f'SHA-1 校验失败: {new_p}')
            _sh(session, f'sync && mv {new_p} {remote_p} && sync && rm -f {stage}')
            log(f'  [ok] {remote_p} ({want_sha1[:10]})')

        _sh(session, 'echo 1 > /tmp/a7r_menu_ok && sync')
    finally:
        # 无论成功失败都尽量把 /usr 恢复只读
        try:
            _sh(session, 'sync && (mount -o remount,ro /usr || true)')
        except BaseException:
            pass

    if reboot:
        log('  [reboot] 正在重启相机...')
        try:
            session.run('sync; reboot', timeout=5.0, force=True)
        except BaseException:
            pass


def main():
    ap = argparse.ArgumentParser(description='A7R III (ILCE-7RM3 FW 3.10) 原厂相机 USB 首次安装工具')
    ap.add_argument('--bundle', required=True, type=Path, help='包含要刷入组件的目录')
    ap.add_argument('--dry-run', action='store_true', help='仅校验本地组件清单与哈希，不连接相机')
    ap.add_argument('--no-reboot', action='store_true', help='刷入完成后不自动重启相机')
    ap.add_argument('--yes', action='store_true', help='跳过交互确认')
    args = ap.parse_args()

    plan, profile_info = collect_plan(args.bundle.resolve())
    print(f'待安装组件 ({len(plan)} 个' + (' + profile' if profile_info else '') + '):')
    for local_p, remote_p, mode, sha1, _ in plan:
        print(f'  {local_p.name:34s} -> {remote_p}  mode={mode}  sha1={sha1[:12]}')
    if profile_info:
        print(f'  {"profile":34s} -> {profile_info[1]}  mode={profile_info[2]}  sha1={profile_info[3][:12]}')

    if args.dry_run:
        print('DRY_RUN_OK')
        return

    if not args.yes:
        ans = input('仅限 ILCE-7RM3 FW 3.10，风险自担。输入 yes 继续刷入相机: ').strip()
        if ans != 'yes':
            print('已取消。')
            return

    sys.path.insert(0, str(ROOT / 'tools'))
    import svc_direct
    session = svc_direct.open_direct_session()
    ok = False
    try:
        install_to_camera(session, plan, profile_info, reboot=not args.no_reboot)
        ok = True
        print('FIRST_INSTALL_DONE')
    finally:
        try:
            if not (ok and not args.no_reboot):
                session.term_off()
                session.close(leave_service_mode=True)
            else:
                session.backend.close()
        except BaseException:
            pass


if __name__ == '__main__':
    if VENV_PY.exists() and os.path.normcase(os.path.abspath(sys.executable)) != os.path.normcase(str(VENV_PY)):
        sys.exit(subprocess.call([str(VENV_PY)] + sys.argv))
    main()
