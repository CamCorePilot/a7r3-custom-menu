#!/bin/bash
for fx in 183 184 185 198 199; do
  f=~/emu/run-fx$fx/run.out
  echo "fx$fx: id1d=$(grep BLREC $f | awk '$3=="1d"' | wc -l) gatehit=$(grep -c GATEHIT $f) calr=$(grep -c '\[calr\] 2623' $f)"
done
cat > /tmp/fx200.sh <<'EOS'
R8B="13:3"
cd ~/a7r3proj
setsid nohup env FX_INPUTS=inputs-fxdmf14 QODER_2623_CLEAR=0 RM3_R8B="$R8B" QODER_PLUGIN=/home/a7r3/emu/rm3lab/build/watch32.so python3 review_20261216/boot10.py fx200 > ~/emu/fx200_driver.log 2>&1 < /dev/null & disown
sleep 3
ps aux | grep -E 'qemu-system-arm|boot10' | grep -v grep | wc -l
EOS
bash /tmp/fx200.sh
