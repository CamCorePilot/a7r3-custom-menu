for d in fx193 fx196 fx197; do
  echo "######## $d ########"
  for a in 0000c03a 0000c038 0000c056 0000c058 0000c059; do
    echo "-- $a"
    grep "r1=$a" ~/emu/run-$d/run.out 2>/dev/null | grep -v 'r2=00000dc3' | head -3
  done
done
