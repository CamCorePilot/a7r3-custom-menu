for d in fx189 fx190 fx191 fx192 fx194 fx195 fx196; do
  echo "== $d =="
  grep 'r1=0000c06a' ~/emu/run-$d/run.out 2>/dev/null | grep -v 'r2=00000dc3' | head -3
  echo -n '1d: '; grep BLREC ~/emu/run-$d/run.out 2>/dev/null | grep -w 1d | wc -l
done
echo '== fx198 status =='
ps aux | grep qemu-system-arm | grep -v grep | wc -l
tail -3 ~/emu/run-fx198/run.out 2>/dev/null
wc -l ~/emu/run-fx198/run.out 2>/dev/null
