#!/usr/bin/env python3
"""emu_ui.py - drive the emulated A7R III (QEMU sony-a7m3 machine) over its HMP monitor socket. Run inside WSL (python3).

usage: emu_ui.py RUN CMD [ARGS...]        RUN = run name; socket is ~/emu/run-RUN/hmp.sock
  hmp "CMD"...              raw HMP commands (use 'sleep S' for a pause)
  shot OUT.png              LCD -> PNG (pure python; QEMU here has no libpng). Prints size and non-black fraction
  wait-ui [TIMEOUT_S]       wait until the LCD is no longer black (first-boot wizard shown)
  keys KEY[:HOLD_MS] ...    sendkey, default hold 150 ms, 0.8 s pause between keys (keys: ret up down left right m p ...)
  wizard [OUTDIR]           first-boot wizard key sequence (A7 III recipe, E0794) with a PPM after every step
  save TAG | load TAG       HMP savevm / loadvm
  montage OUT.png IN.ppm... half-size contact sheet of PPM files (2 columns)
Note: HMP reads a leading '/' after a number as a division, so file names of numeric-argument commands must not start with '/'.
"""
import os
import re
import socket
import struct
import sys
import time
import zlib

HOME = os.path.expanduser("~")


def sock_path(run):
    return os.path.join(HOME, "emu", "run-" + run, "hmp.sock")


def hmp(run, cmds, timeout=60):
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(timeout)
    s.connect(sock_path(run))

    def prompt():
        buf = b""
        while not buf.endswith(b"(qemu) "):
            c = s.recv(65536)
            if not c:
                break
            buf += c
        return buf

    prompt()
    out = []
    for c in cmds:
        if c.startswith("sleep "):
            time.sleep(float(c.split()[1]))
            continue
        s.sendall(c.encode() + b"\n")
        r = prompt().decode(errors="replace")
        r = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", r).replace("\r", "").replace("(qemu) ", "")
        out.append(r.strip().split("\n")[-1] if r.strip() else "")  # last line = real reply, earlier text is echo
    s.close()
    return out


def png(w, h, rgb, dst):
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    open(dst, "wb").write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
                          + chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b""))


def read_ppm(path):
    d = open(path, "rb").read()
    m = re.match(rb"P6\s+(\d+)\s+(\d+)\s+(\d+)\s", d)
    return int(m.group(1)), int(m.group(2)), d[m.end():]


def screendump(run, ppm):
    # relative to QEMU's cwd would also work; absolute path is fine because 'filename' is a string argument here
    hmp(run, ["screendump " + ppm])
    w, h, px = read_ppm(ppm)
    return w, h, px, 1.0 - px.count(0) / max(1, len(px))


def shot(run, out):
    ppm = out[:-4] + ".ppm" if out.endswith(".png") else out + ".ppm"
    w, h, px, nb = screendump(run, ppm)
    png(w, h, px, out)
    return "%dx%d non-black=%.4f -> %s" % (w, h, nb, out)


def wait_ui(run, timeout=400):
    t0 = time.time()
    tmp = os.path.join(HOME, "emu", "run-" + run, "wait.ppm")
    while time.time() - t0 < timeout:
        try:
            _, _, _, nb = screendump(run, tmp)
            if nb > 0.01:
                return "ui up after %.0f s (non-black %.3f)" % (time.time() - t0, nb)
        except (FileNotFoundError, ConnectionError, OSError, AttributeError):
            pass
        time.sleep(2)
    return "TIMEOUT: LCD still black after %d s" % timeout


def keys(run, specs, pause=0.8):
    for sp in specs:
        k, _, hold = sp.partition(":")
        hmp(run, ["sendkey %s %s" % (k, hold or "150")])
        time.sleep(pause + (int(hold) / 1000 if hold else 0))


# First-boot wizard of the A7 III 4.04 (E0794). Each step = list of key specs, then a screenshot.
WIZARD = [
    ["ret:1000"],                      # Language: English
    ["ret"],                           # Privacy Notice
    ["ret"],                           # Set Area/Date/Time
    ["ret"],                           # Area Setting: keep default
    ["down", "ret"],                   # Date/Time Setup -> editor
    ["ret", "down", "down", "ret"],    # editor accept
    ["ret"],                           # PlayMemories information
    ["down", "ret"],                   # software version notice -> shooting screen
]


def wizard(run, outdir):
    os.makedirs(outdir, exist_ok=True)
    files = []
    for i, step in enumerate(WIZARD):
        ppm = os.path.join(outdir, "w%02d.ppm" % i)
        screendump(run, ppm)  # state before the step
        files.append(ppm)
        keys(run, step)
        time.sleep(1.5)
    ppm = os.path.join(outdir, "w%02d.ppm" % len(WIZARD))
    screendump(run, ppm)
    files.append(ppm)
    return files


def montage(out, files):
    ims = [read_ppm(f) for f in files]
    cw, ch = 320, 240
    cols = 2
    rows = (len(ims) + cols - 1) // cols
    canvas = bytearray(cw * cols * ch * rows * 3)
    for n, (w, h, px) in enumerate(ims):
        ox, oy = (n % cols) * cw, (n // cols) * ch
        for y in range(ch):
            row = bytearray()
            src = px[(y * 2) * w * 3:(y * 2) * w * 3 + w * 3]
            for x in range(cw):
                row += src[x * 6:x * 6 + 3]
            o = ((oy + y) * cw * cols + ox) * 3
            canvas[o:o + len(row)] = row
    png(cw * cols, ch * rows, bytes(canvas), out)
    return "%d frames -> %s" % (len(ims), out)


def main(a):
    run, cmd, rest = a[0], a[1], a[2:]
    if cmd == "hmp":
        return "\n".join(hmp(run, rest))
    if cmd == "shot":
        return shot(run, rest[0])
    if cmd == "wait-ui":
        return wait_ui(run, int(rest[0]) if rest else 400)
    if cmd == "keys":
        keys(run, rest)
        return "sent %d" % len(rest)
    if cmd == "wizard":
        outdir = rest[0] if rest else os.path.join(HOME, "emu", "run-" + run, "wiz")
        return "\n".join(wizard(run, outdir))
    if cmd == "save":
        return "\n".join(hmp(run, ["savevm " + rest[0]], timeout=300))
    if cmd == "load":
        return "\n".join(hmp(run, ["loadvm " + rest[0]], timeout=300))
    if cmd == "montage":
        return montage(rest[0], rest[1:])
    return __doc__


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
    else:
        print(main(sys.argv[1:]))
