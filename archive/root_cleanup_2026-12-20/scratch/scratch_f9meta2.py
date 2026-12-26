import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

for p in os.popen('powershell -NoProfile -Command "Get-CimInstance Win32_Process -Filter \\"Name=\'python.exe\'\\" | Where-Object { $_.CommandLine -like \'*svc_daemon.py*\' } | Select-Object -ExpandProperty ProcessId"').read().split():
    try:
        os.kill(int(p), 9)
    except Exception:
        pass
time.sleep(2)
try:
    os.remove(svc_auto.LOCK)
except OSError:
    pass
svc_auto.restore_driver()
print('daemon', svc_auto.start_daemon())
time.sleep(1)
print('term', svc_auto.send('term on', 'term', 30))


def sh(cmd, wait=25):
    return svc_auto.send(cmd, 'sh!', wait)


def text(line):
    m = re.search(r'OK sh! (.*)$', line or '')
    return m.group(1).strip() if m else ''


pid_line = text(sh('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline'))
print('pid line:', pid_line)
pid = int(re.search(r'/proc/(\d+)/cmdline', pid_line).group(1))
boot = text(sh('sh! busybox cat /proc/sys/kernel/random/boot_id'))
stat = text(sh('sh! busybox cat /proc/%d/stat' % pid))
close = stat.rfind(')')
fields = stat[close + 2:].split()
start = int(fields[19])
maps = text(sh('sh! busybox grep viewUnified4 /proc/%d/maps' % pid))
base = int(maps.split('-')[0], 16)
ls = text(sh('sh! ls -li /usr/lib/viewUnified4.so'))
parts = ls.split()
inode = int(parts[0])
mode = parts[1]
uid, gid = int(parts[2]), int(parts[3])
mode_oct = int(mode[1:], 8) if mode.startswith('-') else 0
print('pid', pid, 'boot', boot, 'start', start, 'base', hex(base), 'inode', inode, 'mode %o' % mode_oct, uid, gid)

payload = (b'A7SFQ014' + struct.pack('<II', 1, pid) + bytes(48)).hex()
pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd BF10 %s' % payload, 'pcmd', 90)
time.sleep(1.0)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
m = re.search(r'OK pcmd BF10 (\d+) ([0-9a-f]+)', txt)
if m:
    data = bytes.fromhex(m.group(2))
    w = lambda i: struct.unpack_from('<I', data, i * 4)[0]
    print('ui_tid', w(1956), 'tl.stage', w(1955), 'entry_result', hex(w(1960)), 'known_core', w(1977), 'maps_ok', True)
else:
    print('no BF10')
