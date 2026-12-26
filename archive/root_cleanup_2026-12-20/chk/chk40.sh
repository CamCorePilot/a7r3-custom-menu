#!/bin/bash
for fx in 184 198 199; do
  f=~/emu/run-fx$fx/run.out
  echo "===== fx$fx ====="
  echo 'GATEHIT samples:'
  grep GATEHIT $f | head -3
  echo "L43 count=$(grep -c 'L43' $f)  clear1=$(grep GATEHIT $f | grep -c 'clear=1')"
  grep 'L43' $f | head -2
done
