#!/bin/bash
echo '--- fx198 1c/45/46 lines:'
grep BLREC ~/emu/run-fx198/run.out | awk '$3=="1c" || $3=="45" || $3=="46"' | head -20
echo '--- lens.c id handling:'
grep -n 'case 0x\|id ==\|id==\|0x1c\|0x45\|0x46' ~/sony-a6400-qemu-11.1.3/hw/misc/cxd90045_lens.c | head -40
