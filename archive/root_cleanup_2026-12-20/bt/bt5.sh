#!/bin/bash
L=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/libBTUtils.so
readelf -S "$L" | grep -E 'rodata|data|text|Nr'
echo ---
xxp -s 0x1292a84 -l 512 "$L" 2>/dev/null | head -40 || python3 - "$L" <<'EOF'
import sys
d=open(sys.argv[1],'rb').read()
# find offset of .rodata via readelf done above; just print raw around vaddr using program headers later
EOF
