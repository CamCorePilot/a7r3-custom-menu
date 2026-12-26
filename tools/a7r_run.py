import os
import sys
import time

sys.path.insert(0, r'tools\svc')
import svc_auto


def ensure_daemon():
    if svc_auto.in_service_mode() and os.path.exists(os.path.join(svc_auto.WORK, "daemon.lock")):
        return True
    svc_auto.restore_driver()
    ok = svc_auto.start_daemon()
    print("daemon", ok)
    if not ok:
        return False
    time.sleep(2)
    line = svc_auto.send("term on", "term", 20)
    print("term", line)
    return line and " OK " in line


def sh(cmd, timeout=40):
    pos = os.path.getsize(svc_auto.LOG)
    verb = cmd.split()[0]
    line = svc_auto.send(cmd, verb, timeout)
    time.sleep(0.2)
    with open(svc_auto.LOG, "rb") as f:
        f.seek(pos)
        raw = f.read().decode("utf-8", "replace")
    # strip the "[HH:MM:SS] OK <verb> " prefix from the first line only
    first = raw.splitlines()[0] if raw.splitlines() else ""
    body = raw
    for tag in (" OK ", " ERR "):
        i = first.find(tag)
        if i >= 0:
            j = first.find(" ", i + len(tag))
            body = first[j + 1:] + raw[len(first):]
            break
    print("$ " + cmd)
    print(body.rstrip())
    return line


if __name__ == "__main__":
    if sys.argv[1:] and sys.argv[1] == "up":
        print(ensure_daemon())
    elif sys.argv[1:] and sys.argv[1] == "sh":
        sh(" ".join(sys.argv[2:]))
    elif sys.argv[1:] and sys.argv[1] == "-":
        for line in sys.stdin:
            line = line.rstrip("\n")
            if line.strip():
                try:
                    sh(line)
                except Exception as e:  # noqa: BLE001
                    print("!! %s %s" % (type(e).__name__, e))
