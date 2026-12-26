import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print(svc_auto.send("sh! busybox cat /proc/mounts | busybox tr '\\n' '@'", 'sh!', 30))
