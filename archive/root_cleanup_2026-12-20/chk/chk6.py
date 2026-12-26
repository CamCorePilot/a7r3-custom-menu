script = r'''
for n in 183 184 185; do
  echo "=== fx$n ==="
  ls ~/emu/run-fx$n/run.out 2>/dev/null || echo NO_RUNOUT
  grep -c 2286 ~/emu/run-fx$n/run.out 2>/dev/null
  grep -c 2285 ~/emu/run-fx$n/run.out 2>/dev/null
  grep -c 2287 ~/emu/run-fx$n/run.out 2>/dev/null
done
echo ---
ls -d ~/emu/run-fx205 2>/dev/null && echo FX205_EXISTS || echo FX205_ABSENT
ls ~/a7r3proj/ | grep -i -e feaudit -e inputs | head
'''
open('/tmp/chk6.sh','w').write(script)
print('ok')
