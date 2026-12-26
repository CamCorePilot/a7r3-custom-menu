import os
import re
import struct
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

line = svc_auto.send('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline', 'sh!', 30)
m = re.search(r'/proc/(\d+)/cmdline', line or '')
pid = int(m.group(1))
payload = (b'A7SFQ014' + struct.pack('<II', 1, pid) + bytes(48)).hex()
pos = os.path.getsize(svc_auto.LOG)
svc_auto.send('pcmd BF10 %s' % payload, 'pcmd', 90)
time.sleep(1.5)
with open(svc_auto.LOG, 'rb') as f:
    f.seek(pos)
    txt = f.read().decode('utf-8', 'replace')
mm = re.search(r'OK pcmd BF10 (\d+) ([0-9a-f]+)', txt)
data = bytes.fromhex(mm.group(2))
w = lambda i: struct.unpack_from('<I', data, i * 4)[0]

print('== owner header')
print('phase=%d error=%d ready=%d build=0x%08x' % (w(3), w(4), w(8), w(2)))
print('bootstrap: accepted=%d inflight=%d error=%d mailbox=%#x ingress_error=%d final_requested=%d'
      % (w(315), w(316), w(317), w(318), w(319), w(312)))
print('== lo_status @16')
print('abi=%d bytes=%d build=%d event=%d generation=%d error=%d' % (w(16), w(17), w(18), w(19), w(20), w(21)))
print('act_claim=%d worker_generation=%d bootstrap_state=%d barrier_verified_epoch=%d' % (w(26), w(31), w(38), w(34)))
print('== audio lp_status @42')
print('abi=%d bytes=%d build=%d phase=%d epoch=%d error=%d word=%#x' % (w(42), w(43), w(44), w(45), w(46), w(47), w(48)))
print('== menu mp_power_report @66')
print('abi=%d bytes=%d build=%d pid=%d owner=%d error=%d view_live=%d reference_retained=%d'
      % (w(66), w(67), w(68), w(69), w(70), w(71), w(76), w(78)))
print('control.phase=%d control.epoch=%d control.error=%d control.word=%#x'
      % (w(82), w(83), w(84), w(85)))
print('== verdict')
lp_audio = w(45)
lp_menu = w(82)
print('audio.phase==LP_ACTIVE(0)?', lp_audio == 0, '| menu.control.phase==LP_ACTIVE(0)?', lp_menu == 0)
print('audio.word&3 ==0?', (w(48) & 3) == 0, '| menu.word&3 ==0?', (w(85) & 3) == 0)
