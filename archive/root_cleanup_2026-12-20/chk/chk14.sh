echo 'C06A:'; grep 'r1=0000c06a' ~/emu/run-fx198/run.out | grep -v 'r2=00000dc3'
echo -n '1d: '; grep BLREC ~/emu/run-fx198/run.out | grep -w 1d | wc -l
echo -n 'BLREC total: '; grep -c BLREC ~/emu/run-fx198/run.out
echo '1d lenslog:'; grep '1d d1=' ~/emu/run-fx198/run.out | head -5
echo -n '2286: '; grep -c '00002286' ~/emu/run-fx198/run.out
echo -n '2287: '; grep -c '00002287' ~/emu/run-fx198/run.out
echo 'BLREC ids:'; grep BLREC ~/emu/run-fx198/run.out | awk '{print $3}' | sort | uniq -c | sort -rn | head -10
