for d in fx189 fx193 fx196 fx197 fx198; do
  echo -n "$d BLREC_total: "; grep -c BLREC ~/emu/run-$d/run.out 2>/dev/null
  echo -n "$d NATIVE_PROBE_in_script: "; grep -c 'RM3_NATIVE_PROBE' ~/a7r3proj/$d.sh 2>/dev/null
  echo -n "$d focuslog: "; grep -c 'focuslog' ~/emu/run-$d/run.out 2>/dev/null
  echo -n "$d 1d_lenslog: "; grep -c '1d d1=' ~/emu/run-$d/run.out 2>/dev/null
done
