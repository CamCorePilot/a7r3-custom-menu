#!/bin/bash
f=~/emu/run-fx200/run.out
echo "c06a:"; grep 'r1=0000c06a' $f | head -4
echo "id1d=$(grep BLREC $f | awk '$3=="1d"' | wc -l) gatehit=$(grep -c GATEHIT $f)"
echo 'ids:'; grep BLREC $f | awk '{print $3}' | sort | uniq -c
