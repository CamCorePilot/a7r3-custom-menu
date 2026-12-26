for n in 196 197 198 199 200; do
  f=~/emu/run-fx$n/run.out
  echo "== fx$n =="
  grep -oE '000022(85|86|87)' $f 2>/dev/null | sort | uniq -c
done
