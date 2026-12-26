#!/bin/bash
D=~/emu/pkg/firmware.tar_unpacked/0700_part_image/dev
for f in $(find $D/nflasha15_unpacked/lib $D/nflasha15_unpacked/lib/* -maxdepth 1 -name '*.so' 2>/dev/null; ls $D/nflasha15_unpacked/lib/*.so 2>/dev/null | sort -u); do
  if grep -q 'InfraInputUtil' "$f" 2>/dev/null; then echo "HIT: $f"; fi
done | sort -u | head -20
