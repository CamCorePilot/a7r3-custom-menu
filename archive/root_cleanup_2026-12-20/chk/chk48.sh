#!/bin/bash
for f in fx184 fx185 fx198 fx199 fx200; do
  echo "== $f"
  grep '^WIRE' ~/emu/run-$f/run.out 2>/dev/null | awk '{printf "%s ", $5}' | tr ' ' '\n' | sort | uniq -c | sort -rn | head -16
done
echo == fx198 45/46/1c full frames
grep '^WIRE' ~/emu/run-fx198/run.out | awk '$5=="45"||$5=="46"||$5=="1c"'
