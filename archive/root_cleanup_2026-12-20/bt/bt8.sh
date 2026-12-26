#!/bin/bash
L=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/libObj.so
python3 - "$L" <<'EOF'
import sys,struct
d=open(sys.argv[1],'rb').read()
for code in (0x1c000009,0x1c00000a):
    pat=struct.pack('<I',code)
    offs=[m.start() for m in __import__('re').finditer(__import__('re').escape(pat),d)]
    print(hex(code),[hex(o) for o in offs])
print('---strings full---')
import re
seg=d[0xec6c00:0xec6e00]
print(seg)
EOF
