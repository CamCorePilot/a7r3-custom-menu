#!/bin/bash
echo running=$(ps aux | grep -c '[q]emu-system-arm')
sha256sum ~/emu/rm3lab/build/qemu-system-arm | cut -c1-16
cat > /tmp/fx199.sh <<'EOS'
R8B="10:3"
echo LEN=${#R8B}
cd ~/a7r3proj
setsid nohup env FX_INPUTS=inputs-fxdmf14 QODER_2623_CLEAR=0 RM3_R8B="$R8B" QODER_PLUGIN=/home/a7r3/emu/rm3lab/build/watch32.so python3 review_20261216/boot10.py fx199 > ~/emu/fx199_driver.log 2>&1 < /dev/null & disown
sleep 3
ps aux | grep -E 'qemu-system-arm|boot10' | grep -v grep | wc -l
EOS
bash /tmp/fx199.sh
