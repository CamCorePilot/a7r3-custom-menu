"""Decode the 0x20008 backup blob ("BIN!" table) and diff two dumps.

Blob layout (little endian): b"BIN!" u32 version u32 size u32 stamp u32 count,
then count x (u32 index, u32 value) in ascending index order, then b"FIN!",
zero-padded to the property size.
"""
import struct

MAGIC, END = b"BIN!", b"FIN!"


def parse(blob):
    """bytes -> {index: value}; ValueError when the structure does not check out."""
    if len(blob) < 24 or blob[:4] != MAGIC:
        raise ValueError("not a BIN! table")
    version, size, stamp, count = struct.unpack_from("<4I", blob, 4)
    end = 20 + 8 * count
    if end + 4 > len(blob) or blob[end:end + 4] != END:
        raise ValueError("bad FIN! marker or count")
    out = {}
    for k in range(count):
        idx, val = struct.unpack_from("<II", blob, 20 + 8 * k)
        if idx in out or val > 0xffffffff:
            raise ValueError("duplicate or invalid entry")
        out[idx] = val
    return out


def diff(a, b):
    """{index: (a_value, b_value)} for every index whose value differs (0 when absent)."""
    return {i: (a.get(i, 0), b.get(i, 0)) for i in set(a) | set(b) if a.get(i, 0) != b.get(i, 0)}


if __name__ == "__main__":
    import json
    import re
    import sys

    def load(path):
        with open(path, encoding="utf-8-sig") as f:
            text = f.read()
        if text.lstrip().startswith("{"):
            d = json.loads(text)
            hexstr = d["entries"]["0x20008"] if "entries" in d else d["0x20008"]
        else:  # a send.ps1 reply: "[HH:MM:SS] OK bkr 0x20008 1024 <hex>"
            m = re.search(r"OK bkr 0x0*20008 (\d+) ([0-9a-f]+)", text)
            if not m:
                raise ValueError("no bkr 0x20008 hex in " + path)
            if len(m.group(2)) != 2 * int(m.group(1)):
                raise ValueError("truncated bkr reply in " + path)
            hexstr = m.group(2)
        return parse(bytes.fromhex(hexstr))

    orig = load(r"..\..\dumps\s1\backup_20008_orig.json")
    assert orig[47] == 7 and len(orig) == 99 and 17 not in orig and 56 not in orig  # known original table
    print("orig ok: %d entries, index 47 = %d" % (len(orig), orig[47]))
    for path in sys.argv[1:]:
        live = load(path)
        print("%s: %d entries, diffs: %s" % (path, len(live), sorted(diff(orig, live).items()) or "none"))
