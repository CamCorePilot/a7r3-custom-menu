f=~/emu/run-fx201/run.out
echo "-- actuator --"
grep -oE '000022(85|86|87)' $f | sort | uniq -c
echo "-- 46 focuslog --"
grep ' 46 tgt' $f | head -20
echo "-- 45 focuslog --"
grep ' 45 p4' $f | head -8
echo "-- FOCUS arrive --"
grep -c 'FOCUS arrive' $f
echo "-- 1d count --"
grep BLREC $f | awk '$3=="1d"' | wc -l
echo "-- focus pos final --"
grep -E 'focuslog|CAPTURE_REQ' $f | tail -6
done
