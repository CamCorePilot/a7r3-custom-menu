for a in 0000c03a 0000c038 0000c056 0000c058 0000c059; do
  echo "== $a =="
  grep "r1=$a" ~/emu/run-fx184/run.out | head -6
done
