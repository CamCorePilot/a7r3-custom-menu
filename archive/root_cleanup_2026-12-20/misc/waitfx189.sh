for i in $(seq 1 40); do
  n=$(ps aux | grep -E "qemu-system-arm|boot10" | grep -v grep | wc -l)
  if [ "$n" -eq 0 ]; then echo DONE; break; fi
  sleep 20
done
echo "procs=$(ps aux | grep -E 'qemu-system-arm|boot10' | grep -v grep | wc -l)"
grep -c qququiquit ~/emu/fx189_driver.log
grep 'r1=0000c06a' ~/emu/run-fx189/run.out | head -8
echo "1d=$(grep -c 'BLREC.* 1d ' ~/emu/run-fx189/run.out)"
echo "r8b_hits=$(grep -c 'BLREC.* 08 ' ~/emu/run-fx189/run.out)"
wc -l ~/emu/run-fx189/run.out
