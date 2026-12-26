import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

print('probf', svc_auto.send('sh! ls -l /usr/lib/libproBF.so 2>&1', 'sh!', 25))
print('sen pid', svc_auto.send('sh! busybox grep -l sen.elf /proc/[0-9]*/cmdline 2>/dev/null', 'sh!', 25))
print('all procs', svc_auto.send('sh! for p in /proc/[0-9]*; do c=$(busybox tr "\\0" " " < $p/cmdline 2>/dev/null); [ -n "$c" ] && echo "${p#/proc/} $c"; done', 'sh!', 35))
