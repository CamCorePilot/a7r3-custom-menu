#!/bin/bash
# Build ~/emu/inputs-a7r3-v7 from ~/emu/inputs-a7m3 (output of the repo input builder): the guest /usr partition (nflasha15, ext2) gets our module chain,
# and the guest /tmp vfat (nflasha10) gets guest_profile.sh as /tmp/profile. User space only (debugfs -w, mtools); the sources are never modified.
# usage: make_v7_inputs.sh [NAME]     env: NOTOUCH=1 skip the touch runtime + manifest; MENU=path / OWNER=path override the menu module / owner
set -euo pipefail
NAME=${1:-inputs-a7r3-v7}
P=$HOME/a7r3proj; T=$P/tools/emu; SRC=$HOME/emu/inputs-a7m3; OUT=$HOME/emu/$NAME
MENU=${MENU:-$P/build/ui-v7gfx20/liba7r_menu_product_v21.so}
OWNER=${OWNER:-$P/build/owner-global/liba7r_startup_full_v14.so}
DBG=$(command -v debugfs || echo /usr/sbin/debugfs); FSCK=$(command -v e2fsck || echo /usr/sbin/e2fsck)
BOOT=$((8<<20))                                   # the file holds 8 MiB eMMC boot areas before the user area
P15=$((763363328 + BOOT)); P15LEN=314572800       # nflasha15 /usr (manifest.json start + boot areas), 300 MiB
P10=$((180355072 + BOOT))                         # nflasha10 /tmp vfat
[ -e "$OUT" ] && { echo "refusing to overwrite $OUT"; exit 1; }
mkdir -p "$OUT"
for f in av-cam.bin idt_cam.bin manifest.json nflasha3-Image nflasha3-initrd setting.tar submicro-frames-packaged.bin submicro-frames-powered.bin; do cp "$SRC/$f" "$OUT/"; done
cp "$SRC/emmc.img" "$OUT/emmc.img"
dd if="$OUT/emmc.img" of="$OUT/p15.img" bs=1M skip=$((P15>>20)) count=$((P15LEN>>20)) status=none
LIB=$P/dumps/deploy/artifacts
declare -a FILES=(                      # source|destination in the partition|octal perms
  "$LIB/libIMDB.candidate.so|/lib/libIMDB.so|ORIG"
  "$OWNER|/lib/liba7r_startup_full_v14.so|0555"
  "$MENU|/lib/liba7r_menu_product_v21.so|0555"
  "$LIB/liba7r_full_exit_bridge_v14.so|/lib/liba7r_full_exit_bridge_v14.so|0555"
  "$LIB/capture/liba7r_capture_fresh_v12.so|/lib/liba7r_capture_fresh_v12.so|0555"
  "$LIB/capture/liba7r_exposure_observer_v2.so|/lib/liba7r_exposure_observer_v2.so|0555"
  "$LIB/capture/liba7r_sd_refresh_runtime_v2.so|/lib/liba7r_sd_refresh_runtime_v2.so|0555"
  "$LIB/capture/liba7r_sd_refresh_review.so|/lib/liba7r_sd_refresh_review.so|0555"
)
if [ "${NOTOUCH:-0}" != 1 ]; then
  FILES+=("$P/build/touch-v7/liba7r_touch_full_runtime_v7.so|/lib/liba7r_touch_full_runtime_v7.so|0555"
          "$P/build/touch-v7/a7r_touch_boot_v1.bin|/lib/a7r_touch_boot_v1.bin|0444")
fi
ORIGMODE=$($DBG -R "stat /lib/libIMDB.so" "$OUT/p15.img" 2>/dev/null | sed -n 's/.*Mode: *0*\([0-7]*\).*/\1/p' | head -1)
: > "$OUT/debugfs.cmds"; : > "$OUT/INSTALLED.txt"
for e in "${FILES[@]}"; do
  IFS='|' read -r s d m <<< "$e"
  [ -f "$s" ] || { echo "MISSING source $s"; exit 1; }
  [ "$m" = ORIG ] && m=$ORIGMODE
  m=${m#0}
  printf 'rm %s\nwrite %s %s\nsif %s mode 0100%s\n' "$d" "$s" "$d" "$d" "$m" >> "$OUT/debugfs.cmds"
  printf '%s  %s  mode 0%s\n' "$(sha256sum "$s" | cut -d' ' -f1)" "$d" "$m" >> "$OUT/INSTALLED.txt"
done
$DBG -R "stat /lib/libIMDB.so" "$OUT/p15.img" >/dev/null 2>&1 || { echo "p15.img is not an ext2 image (wrong offset?)"; exit 1; }
$DBG -w -f "$OUT/debugfs.cmds" "$OUT/p15.img" > "$OUT/debugfs.out" 2>&1 || true
for e in "${FILES[@]}"; do
  IFS='|' read -r s d m <<< "$e"
  [ "$($DBG -R "cat $d" "$OUT/p15.img" 2>/dev/null | sha256sum | cut -d' ' -f1)" = "$(sha256sum "$s" | cut -d' ' -f1)" ] && echo "OK   $d" || { echo "DIFF $d"; exit 1; }
done
$FSCK -fn "$OUT/p15.img" 2>&1 | tail -n 1 | cut -c1-160
dd if="$OUT/p15.img" of="$OUT/emmc.img" bs=1M seek=$((P15>>20)) conv=notrunc status=none
dd if="$OUT/emmc.img" bs=1M skip=$((P15>>20)) count=$((P15LEN>>20)) status=none | cmp - "$OUT/p15.img" && echo "splice verified"
rm -f "$OUT/p15.img"
mcopy -o -i "$OUT/emmc.img@@$P10" "$T/guest_profile.sh" ::profile && echo "profile injected"
