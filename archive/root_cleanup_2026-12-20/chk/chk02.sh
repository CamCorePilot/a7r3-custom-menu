for n in 183 184 185; do
  f=~/emu/run-fx$n/run.out
  echo "== fx$n =="
  grep -oE '000022(85|86|87)' $f | sort | uniq -c
  grep BLREC $f | awk '$3=="1d"' | head -3
done
