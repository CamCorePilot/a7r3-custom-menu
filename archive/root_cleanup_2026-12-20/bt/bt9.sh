#!/bin/bash
L=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/libObj.so
python3 - "$L" <<'EOF'
import sys,struct
d=open(sys.argv[1],'rb').read()
base=0x1292a84
seg=d[base-0x84:base+0x180]
for i in range(0,len(seg),16):
    row=seg[i:i+16]
    print(hex(base-0x84+i), ' '.join('%02x'%b for b in row), ''.join(chr(b) if 32<=b<127 else '.' for b in row))
EOF
