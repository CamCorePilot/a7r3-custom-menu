#!/bin/bash
find ~/emu -maxdepth 2 -name '*.c' 2>/dev/null | head -20
find ~ -maxdepth 2 -name 'watch32*' 2>/dev/null
find ~/emu/rm3lab -name '*.c' 2>/dev/null | head
ls ~/a7r3proj/*.c 2>/dev/null | head
ls ~/a7r3proj/ | grep -i watch
