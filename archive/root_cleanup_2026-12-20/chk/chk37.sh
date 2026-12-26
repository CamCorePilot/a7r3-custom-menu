#!/bin/bash
echo rc_check; tail -2 ~/emu/run-fx199/run.out | head -1
echo '--- c06a:'
grep 'r1=0000c06a' ~/emu/run-fx199/run.out | head -8
echo "1d=$(grep BLREC ~/emu/run-fx199/run.out | grep -cw 1d) total=$(grep -c BLREC ~/emu/run-fx199/run.out)"
echo '--- gate/2623:'
grep -c GATEHIT ~/emu/run-fx199/run.out
grep -i '2623\|factor' ~/emu/run-fx199/run.out | head -5
