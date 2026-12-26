"""Command-file daemon driving the senser terminal over WinUSB."""
import argparse, os, re, shlex, sys, time, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from senser_session import Senser, device_path, VID_SVC, PID_SVC
from pmca.usb.driver.generic import GenericUsbException

MAX_LOG = 100000
MODEL = "ILCE-7RM3"

def parse_verb(ln):
    """Split a command line into (verb, rest); verbs may contain - and !."""
    m = re.match(r"^\s*([A-Za-z!\-]+)\s*(.*)$", ln)
    return (m.group(1), m.group(2).strip()) if m else ("", ln.strip())

def backup_id(text):
    """Backup property id from decimal or 0x-prefixed hex; ValueError when unusable."""
    try:
        v = int(text.strip(), 0)
    except ValueError:
        raise ValueError("usage: bkr <id> (decimal or 0x...)")
    if not 0 <= v <= 0xffffffff:
        raise ValueError("backup id out of range: %d" % v)
    return v

def read_new_lines(path, pos):
    """Complete, non-empty, non-comment lines appended to path after byte offset pos -> (lines, new_pos)."""
    with open(path, "rb") as f:
        f.seek(pos); data = f.read()
    end = data.rfind(b"\n") + 1  # only complete lines
    lines = [l.strip() for l in data[:end].decode("utf-8", "replace").splitlines()]
    return [l for l in lines if l and not l.startswith("#")], pos + end

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default=os.path.dirname(os.path.abspath(__file__)))
    ap.add_argument("--mode", choices=["attach", "msc"], default="attach")
    args = ap.parse_args()
    work = os.path.abspath(args.work)
    os.makedirs(work, exist_ok=True)
    log_path = os.path.join(work, "out.log"); cmd_path = os.path.join(work, "cmds.txt")
    lock_path = os.path.join(work, "daemon.lock")
    try:
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except OSError:
        print("another daemon is running (lock: %s)" % lock_path, file=sys.stderr); sys.exit(1)

    def note(s):
        line = "[%s] %s" % (time.strftime("%H:%M:%S"), s)
        if len(line) > MAX_LOG: line = line[:MAX_LOG] + " ... [truncated]"
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n"); f.flush()
        print(line[:300], flush=True)  # the same progress on the console for the human at the keyboard

    def handle(ln, session):
        verb, rest = parse_verb(ln)
        try:
            if verb == "hasp": note("OK hasp %s" % session.hasp().hex()); return True
            if verb == "bkr":
                id = backup_id(rest)
                data = session.bkr(id)
                note("OK bkr 0x%08x %d %s" % (id, len(data), data.hex())); return True
            if verb == "probe":
                data = bytes.fromhex(rest.replace(" ", ""))
                out = session.probe(data)
                note("OK probe %d %s" % (len(out), out.hex())); return True
            if verb == "pcmd":
                a = shlex.split(rest)
                if len(a) != 2: raise ValueError("usage: pcmd <hexcmd> <hexdata>")
                out = session.pcmd(int(a[0], 16), bytes.fromhex(a[1]))
                note("OK pcmd %s %d %s" % (a[0], len(out), out.hex())); return True
            if verb == "praw":
                a = shlex.split(rest)
                if len(a) != 2: raise ValueError("usage: praw <hexcmd> <hexdata>")
                res, out = session.praw(int(a[0], 16), bytes.fromhex(a[1]))
                note("OK praw res=%d %d %s" % (res, len(out), out.hex())); return True
            if verb == "push":
                a = shlex.split(rest)
                if len(a) != 2: raise ValueError("usage: push LOCAL REMOTE")
                local, remote = a[0], a[1]
                if not os.path.isabs(local): local = os.path.join(work, local)
                note("OK push %s -> %s (%d bytes)" % (a[0], remote, session.push(local, remote))); return True
            if verb == "pull":
                a = shlex.split(rest)
                if len(a) != 2: raise ValueError("usage: pull REMOTE LOCAL")
                local, remote = a[1], a[0]
                if not os.path.isabs(local): local = os.path.join(work, local)
                real_work = os.path.realpath(work); real_local = os.path.realpath(local)
                if real_local != real_work and not real_local.startswith(real_work + os.sep):
                    raise ValueError("pull local path must stay inside DIR")
                note("OK pull %s -> %s (%d bytes)" % (remote, a[1], session.pull(remote, local))); return True
            if verb == "term":
                sub = rest.split()[0] if rest else ""
                fn = {"on": session.term_on, "off": session.term_off, "reset": session.term_reset}.get(sub)
                if fn is None: raise ValueError("usage: term on|off|reset")
                fn(); note("OK term %s" % sub); return True
            if verb == "sh":
                out = session.run(rest); note("OK sh %s" % out); return True
            if verb == "sh!":
                out = session.run(rest, force=True); note("OK sh! %s" % out); return True
            if verb == "status":
                path = device_path(VID_SVC, PID_SVC)
                note("OK status service-mode=%s" % ("bound" if path else "not bound")); return True
            if verb == "quit": session.term_off(); note("OK quit"); return False
            if verb == "quit-leave": session.term_off(); session._leave = True; note("OK quit-leave"); return False
            raise ValueError("unknown verb: %s" % verb)
        except GenericUsbException:
            raise  # device gone or not answering: the caller logs FATAL and exits 2
        except Exception as e:
            line = "ERR %s %s: %s" % (verb, type(e).__name__, e)
            if not isinstance(e, (ValueError, TimeoutError)): line += "\n" + traceback.format_exc().strip()
            note(line); return True

    open(cmd_path, "a").close()
    cmd_pos = os.path.getsize(cmd_path)  # whatever is already in the file is ignored
    session = None
    try:
        # The owner explicitly authorized unattended service-mode entry (2026-12-08) and revoked the
        # "type the model name" red line; the operator running this tool is the confirm.
        note("service mode auto-accepted for %s/owner authorization" % MODEL)
        if args.mode == "attach": session = Senser.attach()
        else: session = Senser.from_msc(log=note)
        note("READY")
        exit_now = False
        while not exit_now:
            lines, new_pos = read_new_lines(cmd_path, cmd_pos)
            for ln in lines:
                try:
                    cont = handle(ln, session)
                except GenericUsbException as e:
                    note("FATAL USB error: device gone or not answering (%r)" % (e,)); sys.exit(2)
                if not cont: exit_now = True; break
            if exit_now: break
            cmd_pos = new_pos
            time.sleep(0.2)
        return 0
    except KeyboardInterrupt:
        note("Ctrl+C: quitting"); return 0
    except Exception:
        note("STOPPED by an unexpected error:\n" + traceback.format_exc().strip()); return 3
    finally:
        if session is not None:
            try: session.term_off()
            except Exception: pass
            try: session.close(leave_service_mode=getattr(session, "_leave", False))
            except Exception: pass
        try: os.close(lock_fd)  # Windows cannot delete a file that is still open
        except OSError: pass
        try: os.unlink(lock_path)
        except OSError: pass

if __name__ == "__main__":
    sys.exit(main())
