"""Unattended service-mode driver with retries for the v7 bring-up.

  python tools/svc/svc_auto.py run <local.so> <op_hex> [op_hex ...]
  python tools/svc/svc_auto.py stop

Each `run` retries the whole cycle (leave session, restore driver, re-enter service
mode, install the plugin, send pcmd FA00 ops) when the USB session dies mid-way.
"""
import os
import re
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, "dumps", "s1")
LOG = os.path.join(WORK, "out.log")
CMDS = os.path.join(WORK, "cmds.txt")
LOCK = os.path.join(WORK, "daemon.lock")
DAEMON = os.path.join(ROOT, "tools", "svc", "svc_daemon.py")
PY = os.path.join(ROOT, ".venv", "Scripts", "python.exe")
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import senser_session  # noqa: E402


def size(path):
    try:
        return os.path.getsize(path)
    except OSError:
        return 0


def text_from(pos):
    try:
        with open(LOG, "rb") as f:
            f.seek(pos)
            return f.read().decode("utf-8", "replace")
    except OSError:
        return ""


def new_lines(pos):
    return [l for l in text_from(pos).splitlines() if l.startswith("[")]


def wait_match(pos, verb, timeout):
    rx = re.compile(r"\] (?:OK|ERR|FATAL) *%s(?: |$)" % re.escape(verb))
    end = time.time() + timeout
    while time.time() < end:
        for line in new_lines(pos):
            if rx.search(line):
                return line
            if "FATAL" in line:
                return line
        time.sleep(0.25)
    return None


def append(cmd):
    pos = size(LOG)
    with open(CMDS, "a", encoding="ascii") as f:
        f.write(cmd + "\n")
    return pos


def send(cmd, verb=None, timeout=30.0):
    verb = verb or cmd.split()[0]
    pos = append(cmd)
    return wait_match(pos, verb, timeout)


def send_ok(cmd, verb=None, timeout=30.0):
    line = send(cmd, verb, timeout)
    return line, bool(line and " OK " in line)


def in_service_mode():
    return bool(senser_session.present_instances(senser_session.VID_SVC, senser_session.PID_SVC))


def wait_left_service(timeout=75.0):
    end = time.time() + timeout
    while time.time() < end:
        if not in_service_mode():
            return True
        time.sleep(1.0)
    return False


def restore_driver():
    try:
        senser_session.unbind()
    except Exception:  # noqa: BLE001
        pass
    time.sleep(3)


def kill_stale_daemons():
    # multiple svc_daemon.py processes fight over the same USB device and hang every send;
    # clear leftovers before spawning a fresh one (camera is usually fine).
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*svc_daemon.py*' } | ForEach-Object { $_.ProcessId }"],
            capture_output=True, text=True, timeout=20).stdout
        for pid in out.split():
            if pid.strip().isdigit():
                subprocess.run(["taskkill", "/PID", pid.strip(), "/F"],
                               capture_output=True, timeout=10)
    except Exception:  # noqa: BLE001
        pass


def start_daemon():
    kill_stale_daemons()
    if os.path.exists(LOCK):
        try:
            os.remove(LOCK)
        except OSError:
            pass
    mode = "attach" if in_service_mode() else "msc"
    pos = size(LOG)
    subprocess.Popen([PY, DAEMON, "--mode", mode, "--work", WORK], cwd=ROOT,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     stdin=subprocess.DEVNULL, creationflags=0x00000008)
    end = time.time() + 240   # from_msc now retries internally (re-auth + software USB replug); allow it to finish
    while time.time() < end:
        if "READY" in text_from(pos):
            return True
        if "STOPPED" in text_from(pos) or "FATAL" in text_from(pos):
            return False
        time.sleep(0.5)
    return False


def install(local):
    local = os.path.abspath(local).replace("\\", "/")
    steps = [
        ("sh! mount -o remount,rw /usr", "sh!"),
        ("sh! mount -t tmpfs -o size=4m,mode=0755 tmpfs /tmp_bt", "sh!"),
        ('push "%s" /tmp_bt/fa.so' % local, "push"),
        ("sh! cp /tmp_bt/fa.so /usr/lib/libproFA.so; chmod 0555 /usr/lib/libproFA.so; sync", "sh!"),
    ]
    for cmd, verb in steps:
        line, ok = send_ok(cmd, verb, 40)
        print("   ", line)
        if not ok:
            return False
    return True


def payload(op):
    op = op.replace("0x", "")
    return (op + "00" * 16)[:32]


def one_cycle(local, ops):
    if in_service_mode():
        send("quit-leave", "quit-leave", 15)
        wait_left_service(75)
    restore_driver()
    if not start_daemon():
        return False
    time.sleep(2)
    line, ok = send_ok("term on", "term", 20)
    print("   ", line)
    if not ok:
        return False
    if not install(local):
        return False
    for op in ops:
        line = send("pcmd FA00 " + payload(op), "pcmd", 30)
        print("   ", line)
        if line and "FATAL" in line:
            return False
    return True


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    if argv[1] == "stop":
        if in_service_mode():
            send("quit-leave", "quit-leave", 15)
            wait_left_service(75)
        restore_driver()
        print("stopped")
        return 0
    if argv[1] == "cmd":
        line = " ".join(argv[2:])
        print(send(line, line.split()[0], 30))
        return 0
    if argv[1] == "cleanup":
        print(send("sh! rm -f /usr/lib/libproFA.so; sync", "sh!", 30))
        print(send("sh! mount -o remount,ro /usr", "sh!", 30))
        print(send("sh! grep -E \" /usr \" /proc/mounts", "sh!", 20))
        if in_service_mode():
            send("quit-leave", "quit-leave", 15)
            wait_left_service(75)
        restore_driver()
        print("cleanup done")
        return 0
    if argv[1] != "run" or len(argv) < 4:
        print(__doc__)
        return 2
    local = argv[2]
    ops = argv[3:]
    for attempt in range(1, 5):
        print("attempt %d" % attempt)
        if one_cycle(local, ops):
            print("cycle ok")
            return 0
        print("cycle failed; retrying")
    print("all attempts failed")
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
