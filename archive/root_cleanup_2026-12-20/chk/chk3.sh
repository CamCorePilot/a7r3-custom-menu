for d in fx184 fx183 fx197; do
  f=~/emu/run-$d/run.out
  echo "== $d =="
  grep GATEHIT $f | head -5
  echo '--- 650a samples:'
  grep '650a' $f | head -6
done
