#!/bin/bash
wc -l ~/emu/rm3lab/build/watch32.c
grep -n 'WRAP\|clock\|ms\|qemu_clock\|timer' ~/emu/rm3lab/build/watch32.c | head -40
