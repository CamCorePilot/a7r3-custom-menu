#!/bin/bash
for fx in 186 187 188 189 190 191 192; do
  d=~/emu/run-fx$fx
  n=$(grep BLREC $d/run.out 2>/dev/null | awk '$3=="1d"' | wc -l)
  vals=$(grep 'r1=0000c06a' $d/run.out 2>/dev/null | grep 'r3=00000001' | grep -o 'r2=[0-9a-f]*' | sort | uniq -c | tr '\n' ' ')
  echo "fx$fx: id1d=$n c06a_set: $vals"
done
