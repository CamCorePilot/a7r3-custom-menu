#!/bin/bash
for fx in 184 198 200; do
  f=~/emu/run-fx$fx/run.out
  echo "===== fx$fx ====="
  echo 'ids:'; grep BLREC $f | awk '{print $3}' | sort | uniq -c | tr '\n' ' '
  echo
  echo "650a WIRE count=$(grep -c '650a' $f)  0a000=$(grep -ci 'A000' $f)"
done
