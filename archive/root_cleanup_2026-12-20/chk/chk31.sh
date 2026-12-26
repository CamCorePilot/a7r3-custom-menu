#!/bin/bash
for fx in 183 184 185; do
  f=~/emu/run-fx$fx/run.out
  echo "===== fx$fx ====="
  if [ -f "$f" ]; then
    echo "-- c06a lines:"
    grep 'r1=0000c06a' $f | head -8
    echo "-- 1d BLREC: $(grep BLREC $f | grep -cw 1d) / total $(grep -c BLREC $f)"
  else echo MISSING; fi
done
echo '===== rm3lab listing ====='
ls -la ~/emu/rm3lab/ 2>/dev/null | head -30
ls -la ~/emu/rm3lab/build/ 2>/dev/null | head -30
