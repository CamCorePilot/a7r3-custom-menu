"""Read-only NAND partition image backup over the senser file API.

  python tools/svc/backup_nand.py start   # run in background; resumes from dumps/backup_nand/state.json
  python tools/svc/backup_nand.py status

Skips /log (500MB) and the Android partitions; everything else in mount.conf is imaged raw.
Each device is dumped in 1 MiB chunks via busybox dd into /tmp_bt (tmpfs), pulled, appended.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import svc_auto  # noqa: E402

WORK = os.path.join(ROOT, "dumps", "backup_nand")
STATE = os.path.join(WORK, "state.json")
CHUNK = 1 << 20
DEVICES = [
    ("nflasha15", 314572800), ("nflasha5", 62914560), ("nflasha3", 50331648),
    ("nflasha12", 41943040), ("nflasha2", 20971520), ("nflasha18", 20971520),
    ("nflasha10", 12582912), ("nflasha4", 12582912), ("nflasha7", 8388608),
    ("nflasha1", 8323072), ("nflasha6", 16777216), ("nflasha13", 4194304),
]


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return {"done": {}}


def save_state(st):
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f)
    os.replace(tmp, STATE)


def ensure_session():
    if svc_auto.in_service_mode() and os.path.exists(svc_auto.LOCK):
        line = svc_auto.send("sh! echo alive", "sh!", 15)
        if line and " OK " in line:
            return True
    if svc_auto.in_service_mode():
        svc_auto.send("quit-leave", "quit-leave", 15)
        svc_auto.wait_left_service(75)
    svc_auto.restore_driver()
    if not svc_auto.start_daemon():
        return False
    time.sleep(2)
    line, ok = svc_auto.send_ok("term on", "term", 20)
    print("session:", line)
    return ok


def ensure_tmpfs():
    line, ok = svc_auto.send_ok("sh! mount -t tmpfs -o size=4m,mode=0755 tmpfs /tmp_bt", "sh!", 25)
    return ok or (line and " ERR " in line)  # already mounted is acceptable


def dump(dev, total, done):
    img = os.path.join(WORK, dev + ".img")
    if os.path.exists(img):
        actual = os.path.getsize(img)
        if actual > done:
            done = actual
        elif actual < done:
            raise SystemExit("%s size %d < state %d" % (img, actual, done))
    with open(img, "ab") as f:
        off = done
        while off < total:
            n = min(CHUNK, total - off)
            blocks = n // 65536
            blocks = max(1, blocks)
            cmd = "sh! dd if=/dev/%s of=/tmp_bt/c.bin bs=65536 count=%d skip=%d" % (dev, blocks, off // 65536)
            line = svc_auto.send(cmd, "sh!", 60)
            if line is None or "FATAL" in line:
                return off
            remote = "/tmp_bt/c.bin"
            local = os.path.join(svc_auto.WORK, "chunk.part")
            if os.path.exists(local):
                os.remove(local)
            line = svc_auto.send('pull %s "%s"' % (remote, local.replace("\\", "/")), "pull", 120)
            if not line or "FATAL" in line or "ERR" in line:
                return off
            got = os.path.getsize(local)
            if got != n:
                return off
            with open(local, "rb") as g:
                f.write(g.read())
            os.remove(local)
            off += n
            f.flush()
            state = load_state()
            state["done"][dev] = off
            save_state(state)
            print("%s %d/%d (%.1f%%)" % (dev, off, total, 100.0 * off / total), flush=True)
    return off


def main(argv):
    os.makedirs(WORK, exist_ok=True)
    if len(argv) > 1 and argv[1] == "status":
        st = load_state()
        for d, total in DEVICES:
            print("%-10s %d/%d" % (d, st["done"].get(d, 0), total))
        return 0
    st = load_state()
    while True:
        if not ensure_session():
            print("no session; retrying in 30s", flush=True)
            time.sleep(30)
            continue
        ensure_tmpfs()
        progressed = False
        for dev, total in DEVICES:
            done = st["done"].get(dev, 0)
            if done >= total:
                continue
            end = dump(dev, total, done)
            st = load_state()
            if end < total:
                print("session lost on %s at %d; reconnecting" % (dev, end), flush=True)
                break
            progressed = True
        if all(st["done"].get(d, 0) >= t for d, t in DEVICES):
            print("backup complete", flush=True)
            return 0
        if not progressed:
            time.sleep(5)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
