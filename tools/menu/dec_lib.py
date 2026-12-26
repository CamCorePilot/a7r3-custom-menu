"""Offline helpers for the S1 settings-tree decode: ELF symbols + relocation-resolved static data of CautionConfig.so, and the live .bss from the camera.
Node object = 10 little-endian words at its live VA (in .bss, VA 0x9ad010..): w0 vtable, w1 children array ptr, w2 child count, w3 ptr to an 8-byte
holder {property list ptr, entry count}, w4 parent node ptr (or a ptr outside the lib for top-level nodes), w5 kind, w6, w7 id, w8 id copy, w9 flag.
Runtime pointers are lib VA + BASE; static child arrays and property lists live in the .so file and need their relocations applied (static_word)."""
import json, struct

LIBF = r"C:\Claude document\a7r3_fw_v310\unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\CautionConfig.so"
REG = r"C:\Claude document\a7r3_fw_v310\dumps\s1\node_objects.json"
BSSF = r"C:\Claude document\a7r3_fw_v310\dumps\s1\bss_live.bin"
BASE, BSS_VA = 0x15c8e000, 0x9ad010

lib = open(LIBF, "rb").read()
phoff, = struct.unpack_from("<I", lib, 0x1c); phentsize, phnum = struct.unpack_from("<HH", lib, 0x2a)
loads = []
for i in range(phnum):
    t, off, va, pa, fsz, msz, fl, al = struct.unpack_from("<8I", lib, phoff + i * phentsize)
    if t == 1: loads.append((va, off, fsz, msz))

def va2off(va):
    for lva, loff, fsz, msz in loads:
        if lva <= va < lva + fsz: return loff + va - lva
    return None

shoff, = struct.unpack_from("<I", lib, 0x20); shentsize, shnum = struct.unpack_from("<HH", lib, 0x2e)
secs = [struct.unpack_from("<IIIIIIIIII", lib, shoff + i * shentsize) for i in range(shnum)]

def cstr_at(off):
    return lib[off:lib.find(b"\0", off)].decode("latin1")

syms = []      # all symtab/dynsym entries: (name, value, size, info, shndx, table)
dynsym = []
for si, s in enumerate(secs):
    _, typ, _, _, off, size, link, _, _, _ = s
    if typ in (2, 11):
        stroff = secs[link][4]
        for i in range(size // 16):
            n, v, sz, info, oth, shn = struct.unpack_from("<IIIBBH", lib, off + i * 16)
            e = (cstr_at(stroff + n), v, sz, info, shn, typ)
            syms.append(e)
            if typ == 11: dynsym.append(e)

relocs = {}    # r_offset(va) -> (type, symindex)
for s in secs:
    _, typ, _, _, off, size, _, _, _, ent = s
    if typ == 9:
        for i in range(size // 8):
            ro, ri = struct.unpack_from("<II", lib, off + i * 8)
            relocs[ro] = (ri & 255, ri >> 8)

def static_word(va):
    """32-bit word at a static VA with its relocation applied (ABS32 -> symbol value + stored, RELATIVE -> stored)."""
    o = va2off(va)
    if o is None: return None
    v, = struct.unpack_from("<I", lib, o)
    r = relocs.get(va)
    if r:
        t, si = r
        if t == 2 and si < len(dynsym): return (dynsym[si][1] + v) & 0xffffffff
        if t == 23: return v
        if t == 21 and si < len(dynsym): return dynsym[si][1]   # GLOB_DAT
    return v

reg = json.load(open(REG))
objs = reg["objs"]                       # [va, size, name, shndx] node objects (in .bss)
node_by_va = {o[0]: o[2] for o in objs}
node_va = {o[2]: o[0] for o in objs}
bss = open(BSSF, "rb").read()

def live_word(va): return struct.unpack_from("<I", bss, va - BSS_VA)[0]
def in_bss(va): return BSS_VA <= va < BSS_VA + len(bss)
def node_words(va): return [live_word(va + 4 * i) for i in range(10)]
def rel(p): return p - BASE if p >= BASE else None
