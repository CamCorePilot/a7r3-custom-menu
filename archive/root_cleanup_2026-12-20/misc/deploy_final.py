import hashlib
import os
import struct
import sys
import time

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import svc_auto  # noqa: E402

NONCE = "a7b3c5d9e1f2040618283a4c5e6f7081"
ART = os.path.join(ROOT, "dumps", "deploy", "artifacts")
WORK = svc_auto.WORK
os.makedirs(WORK, exist_ok=True)


def sh(cmd, timeout=40):
    line = svc_auto.send(cmd, cmd.split()[0], timeout)
    print(cmd[:70], "=>", line)
    return line


def push(local, remote, timeout=60):
    line = svc_auto.send('push "%s" %s' % (local.replace("\\", "/"), remote), "push", timeout)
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
sh("sh! cp /usr/lib/libIMDB.so /usr/lib/libIMDB.a7r-stock-%s.so" % NONCE, 30)
sh("sh! chown 57285:1000 /usr/lib/libIMDB.a7r-stock-%s.so" % NONCE, 20)
sh("sh! chmod 0555 /usr/lib/libIMDB.a7r-stock-%s.so" % NONCE, 20)
push(os.path.join(ART, "libIMDB.candidate.so"), "/tmp_bt/cand")
sh("sh! cp /tmp_bt/cand /usr/lib/libIMDB.a7r-candidate-%s.so" % NONCE, 30)
sh("sh! chown 57285:1000 /usr/lib/libIMDB.a7r-candidate-%s.so" % NONCE, 20)
sh("sh! chmod 0555 /usr/lib/libIMDB.a7r-candidate-%s.so" % NONCE, 20)
sh("sh! sync; mount -o remount,ro /usr", 25)
push(os.path.join(ART, "a7r3-commit.elf"), "/tmp_bt/commit")
sh("sh! chmod 0555 /tmp_bt/commit; /tmp_bt/commit --verify", 30)
sh("sh! /tmp_bt/commit --commit", 30)
line = sh("sh! cat /proc/sys/kernel/random/boot_id", 20)
boot_id = line.split("OK sh! ")[-1].strip() if line and "OK sh!" in line else ""
print("boot_id", boot_id)

cand = open(os.path.join(ART, "libIMDB.candidate.so"), "rb").read()
digest = hashlib.sha256(cand).digest()


def record(seq, phase, boot):
    b = bytearray(256)
    b[0:8] = b"A7GXST01"
    struct.pack_into("<IIQII", b, 8, 1, 256, seq, phase, 0)
    b[32:48] = bytes.fromhex(NONCE)
    b[48:88] = boot.encode().ljust(40, b"\0")
    b[88:120] = digest
    struct.pack_into("<I", b, 120, 0)
    b[224:256] = hashlib.sha256(bytes(b[:224])).digest()
    return bytes(b)


if boot_id:
    open(os.path.join(WORK, "state.a"), "wb").write(record(1, 2, boot_id))
    open(os.path.join(WORK, "state.b"), "wb").write(record(2, 1, "00000000-0000-0000-0000-000000000001"))
    push(os.path.join(WORK, "state.a"), "/tmp_bt/state.a")
    push(os.path.join(WORK, "state.b"), "/tmp_bt/state.b")
    sh("sh! mkdir -p /tmp/a7r3-startup-full-v14; cp /tmp_bt/state.a /tmp_bt/state.b /tmp/a7r3-startup-full-v14/", 30)
    sh("sh! chmod 0700 /tmp/a7r3-startup-full-v14; chmod 0600 /tmp/a7r3-startup-full-v14/state.a /tmp/a7r3-startup-full-v14/state.b; sync", 30)
    sh("sh! ls -l /tmp/a7r3-startup-full-v14", 20)
sh("sh! sync; reboot", 8)
time.sleep(50)
