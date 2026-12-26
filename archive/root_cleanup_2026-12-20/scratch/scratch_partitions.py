import sys

sys.path.insert(0, r'tools\svc')
import svc_auto

for cmd in ('sh! busybox cat /proc/partitions',
            'sh! ls /sys/block',
            'sh! ls /dev | busybox grep -c mmc',
            'sh! busybox grep -c "sd_refresh" /proc/152/maps',
            'sh! busybox grep -c "sd_refresh\\|proBD" /proc/152/maps'):
    print(cmd[4:60])
    print('   ', svc_auto.send(cmd, 'sh!', 30))
