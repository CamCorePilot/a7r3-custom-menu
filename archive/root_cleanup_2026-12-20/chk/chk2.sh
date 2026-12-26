for d in fx193 fx196 fx197 fx183; do
  f=~/emu/run-$d/run.out
  echo "== $d =="
  echo -n 'GATEHIT: '; grep -c GATEHIT $f 2>/dev/null || echo 0
  echo -n 'L43: '; grep -c 'L43' $f 2>/dev/null || echo 0
  echo -n '650a: '; grep -c '650a' $f 2>/dev/null || echo 0
  echo -n 'focuslog: '; grep -c focuslog $f 2>/dev/null || echo 0
done
