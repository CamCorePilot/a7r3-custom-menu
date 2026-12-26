import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto


def run(cmd, tag):
    print('%-18s %s' % (tag, svc_auto.send('sh! ' + cmd, 'sh!', 30)))


run('busybox cat /proc/self/maps | busybox grep -c libz', 'with preload')
run('rm -f /etc/ld.so.preload; ls /etc/ld.so.preload 2>&1', 'remove')
time.sleep(1)
run('busybox cat /proc/self/maps | busybox grep -c libz', 'without preload')
run("busybox cat /proc/self/maps | busybox grep -o '/[^ ]*' | busybox sort -u | busybox tail -14", 'libs of new proc')
