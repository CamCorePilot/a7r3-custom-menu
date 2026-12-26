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


def bc(op, nonce):
    payload = (b'A7M16S01' + struct.pack('<II', op, 0) + nonce).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BC10 %s' % payload, 'pcmd', 60)
    time.sleep(1.0)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BC10 (\d+) ([0-9a-f]+)', txt)
    return bytes.fromhex(m.group(2)) if m else None


def bf(pid):
    payload = (b'A7SFQ014' + struct.pack('<II', 1, pid) + bytes(48)).hex()
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd BF10 %s' % payload, 'pcmd', 90)
    time.sleep(1.0)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd BF10 (\d+) ([0-9a-f]+)', txt)
    return bytes.fromhex(m.group(2)) if m else None


def f910(pid, ui_tid, nonce):
    boot = text(sh('sh! busybox cat /proc/sys/kernel/random/boot_id'))
    stat = text(sh('sh! busybox cat /proc/%d/stat' % pid))
    start = int(stat[stat.rfind(')') + 2:].split()[19])
    ls = text(sh('sh! ls -li /usr/lib/viewUnified4.so')).split()
    inode, mode_s, uid, gid = int(ls[0]), ls[1], int(ls[3]), int(ls[4])
    mode = 0
    for i, ch in enumerate(mode_s[1:]):
        if ch in 'rwx':
            mode |= {'r': 4, 'w': 2, 'x': 1}[ch] << (8 - (i // 3) * 3 - (i % 3))
    meta = {'major': 252, 'minor': 15, 'inode': inode, 'base': 0, 'uid': uid, 'gid': gid, 'mode': mode}
    packet = codec.request(2, nonce, (boot, pid, start), ui_tid, meta)
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send('pcmd F910 %s' % packet[4:].hex(), 'pcmd', 120)
    time.sleep(2.0)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        txt = f.read().decode('utf-8', 'replace')
    m = re.search(r'OK pcmd F910 (\d+) ([0-9a-f]+)', txt)
    if not m:
        return None, txt[-160:]
    data = bytes.fromhex(m.group(2))
    try:
        return codec.reply(data, 2, nonce), ''
    except Exception as e:
        return None, 'decode: %s' % e


pid = int(re.search(r'/proc/(\d+)/cmdline', text(sh('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline'))).group(1))
d = bc(2, b'\x5a' * 16)
nonce = bf(pid)
ui_tid = struct.unpack_from('<I', nonce, 1956 * 4)[0]
print('ui_tid', ui_tid, 'tl.stage', struct.unpack_from('<I', nonce, 1955 * 4)[0])

# open our page through the module's test path
mod_nonce = d[64 + 1132:64 + 1148]
bc(6, mod_nonce)
time.sleep(2)
r = bc(2, mod_nonce)
if r:
    rr = r[64:64 + 1148]
    u = lambda o: struct.unpack_from('<I', rr, o)[0]
    print('menu: calls=%d live=%d opens=%d active=%d' % (u(48), u(68), u(196), u(204)))

h, err = f910(pid, ui_tid, bytes(range(1, 17)))
if not h:
    print('F910 failed:', err)
else:
    print('F910 header:', {k: h[k] for k in ('version', 'op', 'result', 'flags', 'pid', 'tid')})
    rt = h.get('runtime', {})
    print('runtime state=%s installed=%s armed=%s last_error=%s install_count=%s'
          % (rt.get('state'), rt.get('installed'), rt.get('armed'), rt.get('last_error'), rt.get('install_count')))
