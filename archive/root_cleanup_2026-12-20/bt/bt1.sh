#!/bin/bash
L=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/libBTUtils.so
file "$L" | cut -c1-120
echo ---
nm -D "$L" 2>/dev/null | grep -iE 'SendEvt|Input|Key' | head -30
echo ---
nm "$L" 2>/dev/null | grep -iE 'SendEvtToInput' | head
