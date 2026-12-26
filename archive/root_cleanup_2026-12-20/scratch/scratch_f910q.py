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


pid_line = text(sh('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline'))
pid = int(re.search(r'/proc/(\d+)/cmdline', pid_line).group(1))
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
packet = codec.request(2, nonce, (boot, pid, start), ui_tid, meta)
body = packet[4:]
pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd F910 %s' % body.hex(), 'pcmd', 120)
time.sleep(2.0)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
m = re.search(r'OK pcmd F910 (\d+) ([0-9a-f]+)', txt)
if not m:
    print('no reply:', txt[-200:])
    raise SystemExit(1)
data = bytes.fromhex(m.group(2))
h = codec.reply(data, 2, nonce)
print('header:', {k: h[k] for k in ('version', 'op', 'result', 'flags', 'pid', 'tid')})
meta_d = h.get('meta', {})
print('meta:', {k: meta_d.get(k) for k in ('lib_base', 'obj_base', 'manager', 'phase', 'callbacks', 'callback_pid', 'dispatch_flag', 'identity_valid', 'bind_stage', 'last_error')})
rt = h.get('runtime', {})
for k in ('state', 'installed', 'armed', 'gate', 'inflight', 'last_error', 'viewsystem', 'callback_cell',
          'hook_callback', 'raw_callbacks', 'original_callbacks', 'timers_scheduled', 'install_count', 'detach_count',
          'centers_queued', 'tap_phase', 'power_state', 'power_error'):
    if k in rt:
        v = rt[k]
        print('  %-18s %s' % (k, hex(v) if isinstance(v, int) and v > 9 else v))
prog = h.get('discovery', {}).get('progress', {})
if prog:
    print('progress:', {k: prog.get(k) for k in ('abi', 'bytes', 'phase', 'file_index', 'file_count', 'file_done',
                                                  'total_file_bytes', 'steps', 'last_io_bytes', 'active', 'queued', 'result')})
