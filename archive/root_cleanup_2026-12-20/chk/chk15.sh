ls ~/emu/rm3lab/*.c ~/emu/rm3lab/build/*.so 2>/dev/null
grep -l watch32 ~/emu/rm3lab/*.c 2>/dev/null
grep -n -e 'qemu_clock_get_ms' -e 'CLOCK_VIRTUAL' -e 'gettimeofday' ~/emu/rm3lab/watch32.c 2>/dev/null | head -10
