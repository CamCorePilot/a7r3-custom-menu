#!/bin/sh
# Injected into the emulated camera as /tmp/profile (= /etc/profile, same vfat). On the real camera that file starts a7r-boot-guard,
# which creates /tmp/a7r3-startup-full-v14 (mode 0700 root); our startup owner refuses to publish READY without it and then pauses the menu module.
# The guest vfat uses Sony posix_attr, so the mode must be set from inside the guest. Keep this file SIMPLE: the camera busybox ash
# crashes on foreground commands and fancier constructs, and busybox has no tr/grep applets (only `busybox NAME` works).
OUT=/dev/console; [ -c "$OUT" ] || OUT=/dev/ttyAM0
B=busybox
say() { echo "EMU> $*" > "$OUT" 2>/dev/null; }
say "profile started: $($B cat /proc/uptime)"
( $B mkdir /tmp/a7r3-startup-full-v14 2>/dev/null; $B chmod 700 /tmp/a7r3-startup-full-v14
  n=0; last=0
  while [ $n -lt 800 ]; do
    n=$((n+1)); $B sleep 2
    if [ -f /tmp/a7r_trace.txt ]; then
      sz=$($B wc -c < /tmp/a7r_trace.txt)
      if [ "$sz" != "$last" ]; then
        last=$sz
        say "trace size=$sz up=$($B cat /proc/uptime)"
        $B tail -n 14 /tmp/a7r_trace.txt | while read -r l; do say "T $l"; done
      fi
    fi
  done ) &
