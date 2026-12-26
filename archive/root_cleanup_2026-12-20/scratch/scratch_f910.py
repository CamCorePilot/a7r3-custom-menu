import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'src\a7r3-full-touch\service-sidecar')
import svc_auto
import codec


def sh(cmd, wait=25):
    return svc_auto.send(cmd, 'sh!', wait)


def text(line):
    m = re.search(r'OK sh! (.*)$', line or '')
    return m.group(1).strip() if m else ''


pid = int(re.search(r'/proc/(\d+)/cmdline', text(sh('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline'))).group(1))
boot = text(sh('sh! busybox cat /proc/sys/kernel/random/boot_id'))
stat = text(sh('sh! busybox cat /proc/%d/stat' % pid))
start = int(stat[stat.rfind(')') + 2:].split()[19])
ls = text(sh('sh! ls -li /usr/lib/viewUnified4.so')).split()
inode, mode_s, uid, gid = int(ls[0]), ls[1], int(ls[3]), int(ls[4])
mode = 0
for i, ch in enumerate(mode_s[1:]):
    if ch in 'rwx':
        mode |= {'r': 4, 'w': 2, 'x': 1}[ch] << (8 - (i // 3) * 3 - (i % 3))

payload = (b'A7SFQ014' + struct.pack('<II', 1, pid) + bytes(48)).hex()
pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd BF10 %s' % payload, 'pcmd', 90)
time.sleep(1.0)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
frame = bytes.fromhex(re.search(r'OK pcmd BF10 (\d+) ([0-9a-f]+)', txt).group(2))
ui_tid = struct.unpack_from('<I', frame, 1956 * 4)[0]

meta = {'major': 252, 'minor': 15, 'inode': inode, 'base': 0, 'uid': uid, 'gid': gid, 'mode': mode}
nonce = bytes(range(1, 17))
epoch = (boot, pid, start)
packet = codec.request(2, nonce, epoch, ui_tid, meta)
body = packet[4:]  # op 2 = query
print('request', len(body), body[:8], 'pid', pid, 'ui_tid', ui_tid, 'start', start, 'inode', inode, 'mode %o' % mode)

pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd F910 %s' % body.hex(), 'pcmd', 120)
time.sleep(2.0)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
m = re.search(r'OK pcmd F910 (\d+) ([0-9a-f]+)', txt)
if not m:
    print('no F910 reply:', txt[-300:])
    raise SystemExit(1)
data = bytes.fromhex(m.group(2))
print('reply bytes', len(data), data[:8])
try:
    r = codec.reply(data, 2, nonce)
    print('header', {k: r[0][k] for k in ('version', 'op', 'result', 'flags', 'pid', 'tid', 'report_bytes', 'total_bytes', 'build')})
except Exception as e:
    print('decode failed:', e)
