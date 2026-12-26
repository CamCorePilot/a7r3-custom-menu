#!/bin/bash
for f in fx184 fx185 fx198 fx199 fx200; do
  echo "== $f"
  grep -oE 'WIRE [0-9]+ [0-9a-f]+ [0-9a-f]+' ~/emu/run-$f/run.out 2>/dev/null | awk '{print $3, $4}' | sort | uniq -c | sort -rn | head -14
done
