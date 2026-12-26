#!/bin/bash
R=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev
xxp -l 300 ~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/libBTUtils.so 2>/dev/null | head -2
echo --- strings in libBTUtils .rodata:
python3 -c "d=open('/home/a7r3/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/libBTUtils.so','rb').read(); print(d[0x339e:0x3592])" | tr -c '[:print:]' '.' 
echo ---
grep -rln 'KEY_BLUETOOTH' ~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/ 2>/dev/null | head
