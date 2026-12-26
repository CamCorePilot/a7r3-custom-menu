for n in 183 184 185; do
  echo "== fx$n =="
  grep 'r1=0000c06a' ~/emu/run-fx$n/run.out | head -4
  echo "1d=$(grep -c 'BLREC.* 1d ' ~/emu/run-fx$n/run.out)"
done
echo '== fx189 =='
grep 'r1=0000c06a' ~/emu/run-fx189/run.out 2>/dev/null | head -5
echo "1d=$(grep -c 'BLREC.* 1d ' ~/emu/run-fx189/run.out 2>/dev/null)"
wc -l ~/emu/run-fx189/run.out 2>/dev/null
ps aux | grep -E 'qemu-system-arm|boot10' | grep -v grep | wc -l
