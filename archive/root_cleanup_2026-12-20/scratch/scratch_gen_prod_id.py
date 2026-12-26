import hashlib
import pathlib

ROOT = pathlib.Path(r"C:\Deepseek document\a7r3_fw_v310")
ART = ROOT / "dumps/deploy/artifacts"
OUT = ROOT / "src/a7r3-boot-runtime/publishers/commit/production_identity.h"

raw = (ROOT / "src/a7r3-boot-runtime/boot-guard/profile").read_bytes().replace(b"\r\n", b"\n")
(ART / "profile").write_bytes(raw)
nonce = "a7b3c5d9e1f2040618283a4c5e6f7081"

items = [
    ("/tmp/profile", "profile", 292),
    ("/usr/bin/a7r-boot-guard-v21.elf", "a7r-boot-guard-v21.elf", 365),
    ("/usr/lib/liba7r_startup_full_v14.so", "liba7r_startup_full_v14.so", 365),
    ("/usr/lib/libproBF.so", "libproBF.so", 365),
]
lines = [
    "struct payload {const char*path;unsigned bytes,uid,gid,mode;unsigned char hash[32];};",
    "static const struct payload payloads[]={",
]
for cam, local, mode in items:
    data = (ART / local).read_bytes()
    h = hashlib.sha256(data).digest()
    arr = "{" + ",".join(str(b) for b in h) + "}"
    lines.append('{"%s",%d,0,0,%d,%s},' % (cam, len(data), mode, arr))
lines.append("};")
lines.append('#define SOURCE_NAME "libIMDB.a7r-candidate-%s.so"' % nonce)
lines.append('#define RETAINED_ORIGINAL "libIMDB.a7r-original-%s.so"' % nonce)
OUT.write_text("\n".join(lines) + "\n")
print("\n".join(lines))
