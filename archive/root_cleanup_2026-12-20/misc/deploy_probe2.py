import os
import sys
import time

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import svc_auto  # noqa: E402

NONCE = "a7b3c5d9e1f2040618283a4c5e6f7081"
ART = os.path.join(ROOT, "dumps", "deploy", "artifacts")
os.makedirs(svc_auto.WORK, exist_ok=True)


def sh(cmd, timeout=40):
    line = svc_auto.send(cmd, cmd.split()[0], timeout)
    print(cmd[:64], "=>", line)
    return line


def push(local, remote):
    line = svc_auto.send('push "%s" %s' % (local.replace("\\", "/"), remote), "push", 60)
    print("push", os.path.basename(local), "=>", line)
    return line


for _ in range(30):
    if not svc_auto.in_service_mode():
        break
    time.sleep(4)
svc_auto.restore_driver()
print("daemon", svc_auto.start_daemon())
time.sleep(2)
sh("term on", 20)
sh("sh! mount -t tmpfs -o size=4m,mode=0755 tmpfs /tmp_bt", 20)
sh("sh! mount -o remount,rw /usr", 20)
push(os.path.join(ART, "a7r-boot-guard-v21.elf"), "/tmp_bt/g")
sh("sh! cp /tmp_bt/g /usr/bin/a7r-boot-guard-v21.elf", 30)
sh("sh! chmod 0555 /usr/bin/a7r-boot-guard-v21.elf", 20)
sh("sh! cp /usr/lib/libIMDB.so /usr/lib/libIMDB.a7r-stock-%s.so" % NONCE, 30)
sh("sh! ln /usr/lib/libIMDB.so /usr/lib/libIMDB.a7r-ret-$(date +%s).so", 20)
push(os.path.join(ART, "liba7r_probe.so"), "/tmp_bt/probe.so")
sh("sh! cp /tmp_bt/probe.so /usr/lib/liba7r_probe.so", 30)
sh("sh! chmod 0555 /usr/lib/liba7r_probe.so", 20)
push(os.path.join(ROOT, "dumps", "deploy", "probe_imdb.so"), "/tmp_bt/pi.so")
sh("sh! cp /tmp_bt/pi.so /usr/lib/libIMDB.a7r-candidate-%s.so" % NONCE, 30)
sh("sh! chown 57285:1000 /usr/lib/libIMDB.a7r-candidate-%s.so" % NONCE, 20)
sh("sh! chmod 0555 /usr/lib/libIMDB.a7r-candidate-%s.so" % NONCE, 20)
sh("sh! sync; mv /usr/lib/libIMDB.a7r-candidate-%s.so /usr/lib/libIMDB.so" % NONCE, 30)
sh("sh! sync; mount -o remount,ro /usr", 25)
sh("sh! ls -l /usr/lib/libIMDB.so", 20)
sh("sh! sync; reboot", 8)
time.sleep(50)

