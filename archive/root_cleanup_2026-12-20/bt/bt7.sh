#!/bin/bash
L=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/libObj.so
python3 - "$L" <<'EOF'
import sys
d=open(sys.argv[1],'rb').read()
import re
for m in re.finditer(rb'KEY_BLUETOOTH[ -Za-z]*', d):
    print(hex(m.start()), m.group()[:40])
print('---KEY_ other---')
seen=set()
for m in re.finditer(rb'KEY_[A-Z_]{3,40}', d):
    s=m.group().decode()
    if s not in seen:
        seen.add(s)
print(sorted(seen)[:60])
EOF
