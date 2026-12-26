script = r'''
ps aux | grep qemu 2>/dev/null
ps aux | grep '[q]emu-system-arm' | head -3
echo ---
tail -4 ~/emu/run-fx205/run.out | cut -c1-120
'''
open('/tmp/chk8.sh','w').write(script)
print('ok')
