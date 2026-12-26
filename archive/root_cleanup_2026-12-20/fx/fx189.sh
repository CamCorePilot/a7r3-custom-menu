#!/bin/bash
R8B=$(python3 -c "print(','.join('%d:%d'%(1+4*k+j,v) for k in range(25) for j,v in enumerate([k&0xff,2,0xad,0xde])))")
echo LEN=${#R8B}
cd ~/a7r3proj
setsid nohup env FX_INPUTS=inputs-fxdmf14 QODER_2623_CLEAR=0 RM3_R8B="$R8B" QODER_PLUGIN=/home/a7r3/emu/rm3lab/build/watch32.so python3 review_20261216/boot10.py fx189 > ~/emu/fx189_driver.log 2>&1 < /dev/null & disown
sleep 3
ps aux | grep -E 'qemu-system-arm|boot10' | grep -v grep | wc -l
