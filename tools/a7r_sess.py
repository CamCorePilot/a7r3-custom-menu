"""Interactive-ish service session helper for the a7r3 bring-up.

  python tools/a7r_sess.py status
  python tools/a7r_sess.py enter     # msc -> service mode
  python tools/a7r_sess.py sh "cmd"  # one command
  python tools/a7r_sess.py -          # read commands from stdin, one per line
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))
import senser_session  # noqa: E402

WORK = os.path.join(ROOT, "dumps", "s2")
os.makedirs(WORK, exist_ok=True)
LOG = os.path.join(WORK, "sess.log")
_sess = None


def log(line):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), line))


def session(entering=False):
    global _sess
    if _sess is None:
        if senser_session.present_instances(senser_session.VID_SVC, senser_session.PID_SVC):
            log("attach to service mode")
            _sess = senser_session.Senser.attach()
        elif entering:
            log("enter from MSC")
            _sess = senser_session.Senser.from_msc(log=log)
        else:
            raise RuntimeError("no service-mode camera present")
        _sess.term_on()
        time.sleep(0.3)
    return _sess


def sh(cmd, timeout=25, quiet=False):
    s = session()
    out = s.run(cmd, timeout=timeout, force=True)
    if not quiet:
        print("$ " + cmd)
        print(out)
        log("$ %s\n%s" % (cmd, out))
    return out


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    if argv[1] == "status":
        print("service", senser_session.present_instances(senser_session.VID_SVC, senser_session.PID_SVC))
        print("msc", senser_session.present_instances(senser_session.VID_MSC, senser_session.PID_MSC))
        return 0
    if argv[1] == "enter":
        session(entering=True)
        print("ok")
        return 0
    if argv[1] == "sh":
        sh(" ".join(argv[2:]))
        return 0
    if argv[1] == "-":
        for line in sys.stdin:
            line = line.rstrip("\n")
            if not line or line.startswith("#"):
                continue
            try:
                sh(line)
            except Exception as e:  # noqa: BLE001
                print("!! %s: %s" % (type(e).__name__, e))
                log("!! %s %s" % (type(e).__name__, e))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
