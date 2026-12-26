#!/bin/bash
echo '--- driver tail:'
tail -3 ~/emu/fx199_driver.log
echo '--- 1d lines:'
grep BLREC ~/emu/run-fx199/run.out | grep -w 1d
echo '--- focus/pos:'
grep -i 'focuslog\|CAPTURE_REQ\|pos=' ~/emu/run-fx199/run.out | head -10
echo '--- 0d/0c lines (lens id 0x0c/0x0d reply check):'
grep BLREC ~/emu/run-fx199/run.out | awk '{print $3}' | sort | uniq -c
