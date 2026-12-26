for n in 183 184 185; do
  f=~/emu/run-fx$n/run.out
  echo "== fx$n =="
  grep -c 'WRAP' $f 2>/dev/null | head -1
  grep 'WRAP' $f 2>/dev/null | head -3
  grep BLREC $f | awk '$3=="1d"' | wc -l
  grep -c '0x1d' $f 2>/dev/null
done
