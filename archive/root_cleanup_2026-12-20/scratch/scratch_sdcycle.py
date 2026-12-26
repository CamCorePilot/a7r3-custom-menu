import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import senser_session as S
import svc_auto

# 1) leave service mode: camera back to normal MSC with the SD card mounted
print('leave:', svc_auto.send('quit-leave', 'quit-leave', 20))
time.sleep(3)
svc_auto.wait_left_service(90)
svc_auto.restore_driver()
print('msc present:', S.present_instances(S.VID_MSC, S.PID_MSC))
time.sleep(30)  # let the UI mount the card and the audio source read it

# 2) re-enter service mode WITHOUT reboot and read the owner frame
for p in os.popen('wmic process where "name=\'python.exe\'" get ProcessId,CommandLine').read().split('\n'):
    if 'svc_daemon.py' in p:
        try:
            os.kill(int(p.split()[-1]), 9)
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
print('uptime', svc_auto.send('sh! cat /proc/uptime', 'sh!', 20))

line = svc_auto.send('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline', 'sh!', 30)
m = re.search(r'/proc/(\d+)/cmdline', line or '')
pid = int(m.group(1)) if m else 0
print('im pid', pid)
print('touch maps', svc_auto.send('sh! busybox grep -c a7r_touch /proc/%d/maps' % pid, 'sh!', 25))

payload = (b'A7SFQ014' + struct.pack('<II', 1, pid) + bytes(48)).hex()
pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd BF10 %s' % payload, 'pcmd', 90)
time.sleep(1.5)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
mm = re.search(r'OK pcmd BF10 (\d+) ([0-9a-f]+)', txt)
if not mm:
    print('no BF10:', txt[-200:])
    raise SystemExit(1)
data = bytes.fromhex(mm.group(2))
w = lambda i: struct.unpack_from('<I', data, i * 4)[0]
print('audio.phase=%d audio.word=%#x' % (w(45), w(48)))
print('tl: abi=%d bytes=%d attempted=%d stage=%d ui_tid=%d entered=%d entry_result=%#x'
      % (w(1952), w(1953), w(1954), w(1955), w(1956), w(1957), w(1960)))
print('media mounts:', svc_auto.send('sh! busybox grep -c media /proc/mounts', 'sh!', 20))
