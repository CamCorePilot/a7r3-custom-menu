import struct
from capstone import *

ROOT = r"C:\Deepseek document\a7r3_fw_v310"
p = ROOT + r"\unpacked\firmware.tar_unpacked\0700_part_image\dev\nflasha15_unpacked\lib\libsencore.so"
d = open(p, "rb").read()
phoff, = struct.unpack_from("<I", d, 0x1c); pe, pn = struct.unpack_from("<HH", d, 0x2a)
loads = []
for i in range(pn):
    t, off, va, pa, fsz, msz, fl, al = struct.unpack_from("<8I", d, phoff + i * pe)
    if t == 1: loads.append((va, off, fsz))
def off2va(o):
    for va, lo, fsz in loads:
        if lo <= o < lo + fsz: return va + o - lo
    return None
def va2off(va):
    for lva, lo, fsz in loads:
        if lva <= va < lva + fsz: return lo + va - lva
    return None
s_off = 105104
print("string off", hex(s_off), "va", hex(off2va(s_off)))
sva = off2va(s_off)
# find literal-pool references to the string VA and to the string+? (path may start before)
for target in (sva, sva - 10):  # "libpro%02X.so" starts 10 bytes after "/usr/lib/" prefix? string offset found earlier
    pat = struct.pack("<I", target)
    hits = [i for i in range(0, len(d) - 4) if d[i:i+4] == pat]
    print("target", hex(target), "refs", len(hits), [hex(h) for h in hits[:6]])
# disassemble around each ref
md = Cs(CS_ARCH_ARM, CS_MODE_THUMB)
seen = set()
for i in range(0, len(d) - 4):
    if d[i:i+4] == struct.pack("<I", sva):
        va = off2va(i)
        if va is None or va in seen: continue
        seen.add(va)
        start = va - 40
        o = va2off(start)
        print("== ref at", hex(va))
        for ins in md.disasm(d[o:o + 80], start):
            print("  %08x %-8s %s" % (ins.address, ins.mnemonic, ins.op_str))
            if ins.address > va + 16: break
