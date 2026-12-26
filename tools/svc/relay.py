"""relay: run `pmca-console serviceshell` over pipes so Claude can drive it from a file.

The HUMAN types the model-name confirmation in this console (it is forwarded verbatim; nothing here answers it).
Once the REPL prompt `senser>` appears, every new line appended to <work>/cmds.txt is sent to the REPL and all output is
mirrored to <work>/out.log (plus this console). Lines typed in this console are forwarded too.
usage: python relay.py [workdir] [--child EXE ARGS...]     (--child is only for offline tests)"""
import os, subprocess, sys, threading, time

REAL = [r"C:\Claude document\a7r3_fw_v310\tools\pmca-reloaded\pmca-console.exe", "serviceshell", "--lang", "en-US"]
args = sys.argv[1:]
child = REAL
if "--child" in args:
    i = args.index("--child"); child = args[i + 1:]; args = args[:i]
work = os.path.abspath(args[0] if args else r"C:\Claude document\a7r3_fw_v310\dumps\s1")
os.makedirs(work, exist_ok=True)
log_path, cmd_path = os.path.join(work, "out.log"), os.path.join(work, "cmds.txt")
open(cmd_path, "a").close()
cmd_pos = os.path.getsize(cmd_path)  # whatever is already in the file is ignored

p = subprocess.Popen(child, cwd=work, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                     creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)  # a stray Ctrl+C hits this script, not the camera session
log = open(log_path, "ab", buffering=0)
lk, ready = threading.Lock(), threading.Event()

def note(s):
    with lk: log.write(("\n[%s] %s\n" % (time.strftime("%H:%M:%S"), s)).encode())

def send(line):
    with lk:
        p.stdin.write((line + "\n").encode()); p.stdin.flush()
    note(">> " + line)

def pump():
    tail = b""
    while True:
        b = os.read(p.stdout.fileno(), 4096)
        if not b: break
        with lk: log.write(b)
        sys.stdout.buffer.write(b); sys.stdout.buffer.flush()
        tail = (tail + b)[-64:]
        if b"senser>" in tail or b"pmca>" in tail: ready.set()
    note("child output closed")

def typed():  # lines typed by the human in this console (model-name confirmation, or anything else they want)
    for line in sys.stdin:
        try: send(line.rstrip("\r\n"))
        except OSError: return

def watch():
    global cmd_pos
    ready.wait()
    while p.poll() is None:
        with open(cmd_path, "rb") as f:
            f.seek(cmd_pos); data = f.read()
        end = data.rfind(b"\n") + 1  # only complete lines
        for raw in data[:end].decode("utf-8", "replace").splitlines():
            ln = raw.strip()
            if not ln or ln.startswith("#"): continue
            if ln.startswith("@sleep "): time.sleep(float(ln.split()[1])); continue
            send(ln)
        cmd_pos += end
        time.sleep(0.2)

for t in (pump, typed, watch): threading.Thread(target=t, daemon=True).start()
note("relay started, child pid %d: %s" % (p.pid, " ".join(child)))
try:
    while p.poll() is None: time.sleep(0.2)
except KeyboardInterrupt:
    note("Ctrl+C: asking the shell to exit")
    try: send("exit")
    except OSError: pass
    try: p.wait(40)
    except subprocess.TimeoutExpired: note("shell did not exit in 40 s; left running")
time.sleep(0.5)
note("child exited rc=%s" % p.poll())
