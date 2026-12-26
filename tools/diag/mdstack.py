"""Read-only: print thread stacks (module!export+off) from a full user-mode minidump (x64)."""
import struct, sys, bisect

path = sys.argv[1]
d = open(path, "rb").read()
sig, ver, nstreams, dirrva = struct.unpack_from("<4sIII", d, 0)
assert sig == b"MDMP"
streams = {}
for i in range(nstreams):
    t, sz, rva = struct.unpack_from("<III", d, dirrva + 12 * i)
    streams[t] = (sz, rva)

def mstr(rva):
    n, = struct.unpack_from("<I", d, rva)
    return d[rva + 4:rva + 4 + n].decode("utf-16le")

# modules
mods = []
sz, rva = streams[4]
n, = struct.unpack_from("<I", d, rva)
for i in range(n):
    base, size, cks, ts, nrva = struct.unpack_from("<QIIII", d, rva + 4 + 108 * i)
    mods.append((base, size, mstr(nrva).split("\\")[-1]))
mods.sort()
mbases = [m[0] for m in mods]

# memory ranges (Memory64List)
sz, rva = streams[9]
nr, base_rva = struct.unpack_from("<QQ", d, rva)
ranges = []  # (start, size, file_offset)
off = base_rva
for i in range(nr):
    s, ds = struct.unpack_from("<QQ", d, rva + 16 + 16 * i)
    ranges.append((s, ds, off)); off += ds
rstarts = [r[0] for r in ranges]

def rd(addr, n):
    i = bisect.bisect_right(rstarts, addr) - 1
    if i < 0: return None
    s, ds, fo = ranges[i]
    if addr < s or addr + n > s + ds: return None
    return d[fo + (addr - s): fo + (addr - s) + n]

def find_mod(a):
    i = bisect.bisect_right(mbases, a) - 1
    if i >= 0 and a < mods[i][0] + mods[i][1]: return mods[i]
    return None

_exp = {}
def exports(m):
    if m[0] in _exp: return _exp[m[0]]
    base = m[0]; res = []
    try:
        e_lfanew, = struct.unpack("<I", rd(base + 0x3c, 4))
        opt = base + e_lfanew + 24
        magic, = struct.unpack("<H", rd(opt, 2))
        dd = opt + (112 if magic == 0x20b else 96)
        erva, esz = struct.unpack("<II", rd(dd, 8))
        if erva:
            _, _, _, _, _, _, nfun, nnames, afun, anames, aords = struct.unpack("<IIHHIIIIIII", rd(base + erva, 40))
            funs = struct.unpack("<%dI" % nfun, rd(base + afun, 4 * nfun))
            names = struct.unpack("<%dI" % nnames, rd(base + anames, 4 * nnames))
            ords = struct.unpack("<%dH" % nnames, rd(base + aords, 2 * nnames))
            for k in range(nnames):
                nm = b""
                p = base + names[k]
                while True:
                    c = rd(p, 1)
                    if not c or c == b"\0": break
                    nm += c; p += 1
                res.append((funs[ords[k]], nm.decode()))
            res.sort()
    except Exception:
        pass
    _exp[m[0]] = res
    return res

def sym(a):
    m = find_mod(a)
    if not m: return None
    off = a - m[0]
    ex = exports(m)
    if ex:
        keys = [e[0] for e in ex]
        i = bisect.bisect_right(keys, off) - 1
        if i >= 0 and off - ex[i][0] < 0x4000:
            return "%s!%s+%#x" % (m[2], ex[i][1], off - ex[i][0])
    return "%s+%#x" % (m[2], off)

print("modules:", ", ".join("%s@%#x" % (m[2], m[0]) for m in mods if m[2].lower() in ("pmca-console.exe", "winusb.dll", "ntdll.dll")))
sz, rva = streams[3]
n, = struct.unpack_from("<I", d, rva)
for i in range(n):
    tid, susp, pc, prio, teb, sstart, ssize, srva, csize, crva = struct.unpack_from("<IIIIQQIIII", d, rva + 4 + 48 * i)
    ctx = d[crva:crva + csize]
    rsp, = struct.unpack_from("<Q", ctx, 0x98); rip, = struct.unpack_from("<Q", ctx, 0xF8)
    print("\n== thread %d  tid=%d  rip=%s  rsp=%#x" % (i, tid, sym(rip), rsp))
    stack = rd(rsp, min(0x4000, sstart + ssize - rsp)) or b""
    seen = []
    for k in range(0, len(stack) - 7, 8):
        v, = struct.unpack_from("<Q", stack, k)
        m = find_mod(v)
        if m:
            s = sym(v)
            if not seen or seen[-1] != s: seen.append(s)
    for s in seen[:28]: print("   ", s)
