for f in 184 189; do
  grep "r3=00000001" ~/emu/run-fx$f/run.out | awk -v FS=" " '{split($5,a,"r2="); print a[2]}' | sort | uniq -c > /tmp/w_$f.txt
  grep "r3=00000001" ~/emu/run-fx$f/run.out | sed 's/.*r1=\([0-9a-f]*\) r2=\([0-9a-f]*\).*/\1 \2/' | sort -u > /tmp/p_$f.txt
done
join /tmp/p_184.txt /tmp/p_189.txt | awk '$2 != $3 {print}' | head -40
