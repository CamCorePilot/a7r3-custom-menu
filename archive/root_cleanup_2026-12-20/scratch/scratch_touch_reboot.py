import re
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto

# cold boot once more so the owner's optional loader sees a fresh accepted boot
print('reboot:', svc_auto.send('sh! echo 1 > /sys/power/image_drop; sync; reboot', 'sh!', 8) if False else 'skip direct')
try:
    svc_auto.send('sh! echo 1 > /sys/power/image_drop; sync; reboot', 'sh!', 8)
except Exception as e:
    print('   sent', type(e).__name__)
time.sleep(45)
for i in range(12):
    if svc_auto.senser_session.present_instances(svc_auto.senser_session.VID_MSC, svc_auto.senser_session.PID_MSC):
        print('msc back at t+%ds' % (i * 5))
        break
    time.sleep(5)
for p in svc_auto.subprocess.run(['powershell', '-NoProfile', '-Command',
                                  "Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -like '*svc_daemon.py*' } | Select-Object -ExpandProperty ProcessId"],
                                 capture_output=True, text=True).stdout.split():
    try:
        svc_auto.os.kill(int(p), 9)
    except Exception:
        pass
time.sleep(2)
try:
    svc_auto.os.remove(svc_auto.LOCK)
except OSError:
    pass
svc_auto.restore_driver()
print('daemon', svc_auto.start_daemon())
time.sleep(1)
print('term', svc_auto.send('term on', 'term', 25))
print('pid', svc_auto.send('sh! busybox grep -l im.elf /proc/[0-9]*/cmdline', 'sh!', 25))
