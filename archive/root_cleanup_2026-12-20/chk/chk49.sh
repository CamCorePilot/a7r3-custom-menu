#!/bin/bash
echo == GATEHIT fx198
grep GATEHIT ~/emu/run-fx198/run.out | head -30
echo == GATEHIT fx184 (compare)
grep GATEHIT ~/emu/run-fx184/run.out | head -20
echo == watch32 gate code
cat ~/emu/rm3lab/build/watch32.c | sed -n '110,170p'
