#!/bin/bash
L=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/libBTUtils.so
python3 - "$L" <<'EOF'
import sys,struct
d=open(sys.argv[1],'rb').read()
# .text: vaddr 0x25a0 off 0x25a0 (identity for this range)
for va in range(0x317c,0x32d4,2):
    h=struct.unpack_from('<H',d,va)[0]
    print('%04x: %04x'%(va,h))
EOF
