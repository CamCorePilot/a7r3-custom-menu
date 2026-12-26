script = r'''
echo === fx51 run.out ===
grep -c -i jpeg ~/emu/run-fx51/run.out 2>/dev/null
grep -i -e dofam -e dofsh -e dofk ~/emu/run-fx51/serial.log 2>/dev/null | head -20
echo === fx51 card ===
ls -la ~/emu/run-fx51/ | head -12
'''
open('/tmp/chk7.sh','w').write(script)
print('ok')
