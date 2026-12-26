#!/bin/bash
ls -d ~/emu/run-fx1[89]* 2>/dev/null
for fx in 186 187 188 189 190 191 192; do
  d=~/emu/run-fx$fx
  [ -d $d ] || continue
  env_line=$(grep -o 'RM3_R8B=[^ ]*' ~/emu/fx${fx}_driver.log 2>/dev/null | head -1)
  echo "fx$fx: id1d=$(grep BLREC $d/run.out 2>/dev/null | awk '$3==\"1d\"' | wc -l) c06a=$(grep 'r1=0000c06a' $d/run.out 2>/dev/null | grep 'r3=00000001' | awk '{print $NF}' | sort -u | tr '\n' ',') R8B=${env_line:-none}"
done
