import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print('ps', svc_auto.send('sh! busybox ps', 'sh!', 30))
print('self', svc_auto.send('sh! echo $$ ; cat /proc/self/status | busybox grep -E "^(Pid|PPid)"', 'sh!', 25))
