import os
import sys
import time

sys.path.insert(0, r'tools\svc')
import senser_session as s
import svc_auto

svc_auto.restore_driver()
print('daemon', svc_auto.start_daemon())
time.sleep(1)
print('term', svc_auto.send('term on', 'term', 25))
print('libs', svc_auto.send('sh! ls -l /usr/lib/liba7r* /usr/lib/a7r_touch* 2>&1', 'sh!', 30))
os.makedirs(r'build\touch\owner', exist_ok=True)
se = s.Senser.attach()
se.term_on()
time.sleep(0.3)
try:
    se.pull('/usr/lib/liba7r_startup_full_v14.so', r'build\touch\owner\liba7r_startup_full_v14.so')
    print('pulled owner')
except Exception as e:
    print('pull failed:', type(e).__name__, e)
se.close()
