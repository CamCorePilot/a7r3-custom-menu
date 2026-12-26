#!/bin/bash
find /home/a7r3 -maxdepth 6 -name 'capstone' -type d 2>/dev/null | grep -v sony-a6400 | head
find /home/a7r3 -maxdepth 4 -name 'pyvenv.cfg' 2>/dev/null | head
ls /home/a7r3/.local/lib 2>/dev/null
