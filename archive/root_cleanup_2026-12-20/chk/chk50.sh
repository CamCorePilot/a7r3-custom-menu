#!/bin/bash
echo '== fx184 1d frames'
grep '^WIRE' ~/emu/run-fx184/run.out | grep ' 1d ' | head -16
echo '== fx185 1d frames'
grep '^WIRE' ~/emu/run-fx185/run.out | grep ' 1d ' | head -13
echo '== fx198 window 16500-23500 non-0304'
awk '/^WIRE/ {ts=$2+0; if (ts>=16500 && ts<=23500 && $5!="03" && $5!="04") print}' ~/emu/run-fx198/run.out
echo '== fx198 CAPTURE/FOCUS lines'
grep -E 'CAPTURE_REQ|BLREC' ~/emu/run-fx198/run.out | head -20
