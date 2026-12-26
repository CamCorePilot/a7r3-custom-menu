import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

for pat in ('media', 'mmc', 'vfat', 'setting', 'system', 'nflasha'):
    print('%-8s' % pat, svc_auto.send("sh! busybox grep -c %s /proc/mounts" % pat, 'sh!', 20))
