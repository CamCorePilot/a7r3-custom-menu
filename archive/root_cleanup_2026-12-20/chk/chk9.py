script = r'''
grep -n -e dofam -e dofsh -e dofk -e dofe1 ~/emu/run-fx205/serial.log | tail -15
echo ---
grep -c dofe1 ~/emu/run-fx205/serial.log
echo ---
ps aux | grep '[b]oot10' | head -3
echo ---
tail -3 ~/emu/run-fx205/run.out | cut -c1-100
'''
open('/tmp/chk9.sh','w').write(script)
print('ok')
