#!/bin/bash
D=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev/nflasha15_unpacked/lib
L=$D/libInfraBluetoothLowEnergy.so
ls -la $L libBTUtils.so libNetRemote.so libInfraRemoteControlNet.so 2>/dev/null
echo ---
nm -D $L | grep -iE 'InfraInputUtil|RegInput|SendEvt' | head
echo --- strings BLE lib:
strings -a $L | grep -iE 'key|input|util|register' | head -40
