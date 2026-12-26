#!/bin/bash
L=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib/libBTUtils.so
objdump -d "$L" --start-address=0x317c --stop-address=0x32d0 2>/dev/null | tail -n +5
