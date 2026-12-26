#!/bin/bash
ls ~/emu/run-fx222/ | head -20
echo ---
grep -n -iE 'sendkey|focuslog|45 |46 |arrive' ~/emu/run-fx222/*.log 2>/dev/null | head -40
