f=~/emu/run-fx201/run.out
echo "-- BLREC total --"
grep -c BLREC $f
echo "-- id distribution --"
grep BLREC $f | awk '{print $3}' | sort | uniq -c | sort -rn | head -20
echo "-- 45/46 raw --"
grep -E 'BLREC [0-9]+ (45|46) ' $f | head -10
