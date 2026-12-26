#!/bin/bash
ls ~/a7r3proj | head -30
echo ---
ls ~/a7r3proj/.venv/bin 2>/dev/null | head
for p in python3.10 python3.11 python3.12 python3.13; do
  command -v $p >/dev/null && $p -c 'import capstone; print("'$p' ok")' 2>/dev/null
done
echo ---
find /usr/lib/python3/dist-packages /usr/local/lib -maxdepth 1 -iname '*capstone*' 2>/dev/null
find ~ -maxdepth 4 -iname 'capstone*' -not -path '*/firmware*' 2>/dev/null | head
