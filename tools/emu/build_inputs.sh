#!/bin/bash
# Stage 1 step 4: copy our package to ext4 (source stays read-only), run the repo input builder for body ilce_7m3.
# Output: ~/emu/inputs-a7m3 ; log: ~/emu-logs/s1a.log (read the tail only).
set -uo pipefail
L=$HOME/emu-logs; mkdir -p "$L" "$HOME/emu/pkg"
exec >> "$L/s1a.log" 2>&1
SRC=$HOME/a7r3proj/unpacked/firmware.tar_unpacked
PKG=$HOME/emu/pkg/firmware.tar_unpacked
OUT=$HOME/emu/inputs-a7m3
echo "=== $(date +%T) copy package"
[ -d "$PKG" ] || cp -a "$SRC" "$PKG"
du -sh "$PKG"; find "$PKG" -type f | wc -l
echo "=== $(date +%T) builder"
cd "$HOME/prism-research"
[ -e "$OUT" ] && mv "$OUT" "$OUT.old.$(date +%s)"
python3 -m tools.research.qemu_packaged_inputs "$PKG" "$OUT" --body ilce_7m3
echo "builder rc=$?"
ls -la "$OUT" 2>&1 | head -30
