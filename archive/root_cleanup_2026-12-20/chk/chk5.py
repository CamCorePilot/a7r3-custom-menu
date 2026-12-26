import subprocess
script = r'''
for n in 183 184 185:
  d=~/emu/run-fx$n
  echo "=== fx$n ==="
  ls $d/run.out 2>/dev/null || echo NO_RUNOUT
  grep -c 2286 $d/run.out 2>/dev/null
  grep -c 2285 $d/run.out 2>/dev/null
  grep -c 2287 $d/run.out 2>/dev/null
done
echo ---
ls -d ~/emu/run-fx205 2>/dev/null && echo FX205_EXISTS || echo FX205_ABSENT
ls ~/a7r3proj/ | grep -i feaudit
ls ~/a7r3proj/ | grep -i inputs | head
'''
open('/tmp/chk5.sh','w').write(script)
print('ok')
