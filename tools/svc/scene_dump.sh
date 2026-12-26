#!/bin/sh
# Run scene-current.elf on the camera and save its JSON to /tmp_bt/sc.json.
cd /tmp_bt || exit 9
P=$(pidof im.elf) || exit 8
[ -n "$P" ] || exit 8
set -- $(cat /proc/$P/stat)
S=${22}
B=$(cat /proc/sys/kernel/random/boot_id)
./sc "$P" "$S" "$B" > /tmp_bt/sc.json 2>&1
echo "rc=$? pid=$P start=$S boot=$B"
