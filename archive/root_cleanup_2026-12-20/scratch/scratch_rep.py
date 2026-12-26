import os
import struct
import sys

sys.path.insert(0, r'tools\svc')
sys.path.insert(0, r'tools')
import svc_auto

WORK = svc_auto.WORK
BOOT = sys.argv[1] if len(sys.argv) > 1 else '926f12dc-f621-4cc5-b809-7198ca724248'
DIR = '/tmp/a7r3-startup-full-v14'
for remote, name in (('%s/report-%s.bin' % (DIR, BOOT), 'report.bin'),
                     ('%s/failure-%s.bin' % (DIR, BOOT), 'failure.bin')):
    local = os.path.join(WORK, name)
    if os.path.exists(local):
        os.remove(local)
    print(svc_auto.send('pull %s "%s"' % (remote, local.replace("\\", "/")), "pull", 60))
    print(name, os.path.getsize(local) if os.path.exists(local) else 'MISSING')

d = open(os.path.join(WORK, 'report.bin'), 'rb').read()
rep = d[160:]
u = lambda o: struct.unpack_from('<I', rep, o)[0]
print('owner: phase=%d error=%d ready=%d created=%d' % (u(12), u(16), u(8), u(28)))
base = 320 * 4
names = ('abi bytes stage error provider pins accepted last_rc ui_tid ui_start ui_base '
         'ui_manager source_stopped audio_stopped menu_parked finish_error finish_stage '
         'observer_stopped').split()
print('fb:', {n: u(base + i * 4) for i, n in enumerate(names)})
for off, tag in ((512, 'ap'), (832, 'mp'), (1152, 'rr'), (1344, 'f7')):
    print(tag, [u(off + i * 4) for i in range(8)])
print('ready_status', [u(304 + i) for i in range(4)])
print('failure_status', [u(308 + i) for i in range(4)])
print('bundle.s raw', [u(base + i * 4) for i in range(18)])
f = open(os.path.join(WORK, 'failure.bin'), 'rb').read()
print('failure code', struct.unpack_from('<I', f, 132)[0], 'pid', struct.unpack_from('<I', f, 120)[0])
