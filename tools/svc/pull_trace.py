"""Pull the menu module's flight-recorder log from the camera into dumps/s1/.

  python tools/svc/pull_trace.py [LOCALNAME [REMOTE_PATH]]   (default trace_<hhmm>.txt, /tmp/a7r_trace.txt; e.g. REMOTE_PATH /tmp/a7r_lut_survey.bin)

Starts the service daemon if needed (the camera must be on USB in normal mode or already in service mode).
The log (/tmp/a7r_trace.txt) is written by the menu module itself and survives reboots; each boot begins with a 'start' line.
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import svc_auto  # noqa: E402

name = sys.argv[1] if len(sys.argv) > 1 else time.strftime('trace_%H%M.txt')
remote = sys.argv[2] if len(sys.argv) > 2 else '/tmp/a7r_trace.txt'
if not (svc_auto.in_service_mode() and os.path.exists(svc_auto.LOCK)):
    svc_auto.restore_driver()
    print('daemon', svc_auto.start_daemon())
    time.sleep(2)


def run(cmd, verb, wait):
    pos = os.path.getsize(svc_auto.LOG)
    svc_auto.send(cmd, verb, wait)
    time.sleep(1.5)
    with open(svc_auto.LOG, 'rb') as f:
        f.seek(pos)
        return f.read().decode('utf-8', 'replace').strip()


print(run('term on', 'term', 30)[:200])
result = run('pull ' + remote + ' ' + name, 'pull', 120)
print(result[:300])
print('local:', os.path.join(os.path.dirname(svc_auto.LOG), name))
# the daemon reports a failed pull as an ERR line and still exits 0; a caller must not have to read the log
if 'OK pull' not in result:
    sys.exit('pull failed (first USB attempt often fails: run again); remote paths need MSYS_NO_PATHCONV=1 under Git Bash')
