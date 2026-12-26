#!/bin/bash
set -e
[ ! -e ~/emu/inputs-fx225 ] || { echo 'inputs-fx225 already exists'; exit 1; }
cp -a --sparse=always ~/emu/inputs-fx224 ~/emu/inputs-fx225
cd ~/emu/inputs-fx225
debugfs -w -f debugfs.cmds emmc.img > debugfs.out 2>&1 || { echo debugfs_fail; tail -5 debugfs.out; exit 1; }
: > INSTALLED.txt
while read -r op file; do
  [ "$op" = write ] || continue
  [ "$file" = /lib/libIMDB.so ] && continue
done < /dev/null
# recompute hashes for all injected files
awk '$1=="write"{print $3}' debugfs.cmds | while read -r f; do
  debugfs -R "dump $f /tmp/inst_chk" emmc.img 2>/dev/null
  h=$(sha256sum /tmp/inst_chk | cut -d" " -f1)
  mode=$(awk -v t="$f" '$1=="sif" && $2==t {print $4}' debugfs.cmds)
  echo "$h  $f  mode ${mode#0}" >> INSTALLED.txt
done
rm -f /tmp/inst_chk
cat INSTALLED.txt
sha256sum /tmp/x 2>/dev/null
debugfs -R "dump /lib/liba7r_menu_product_v21.so /tmp/chk.so" emmc.img 2>/dev/null
sha256sum /tmp/chk.so ~/emu/fx224-out/liba7r_menu_product_v21.so
rm -f /tmp/chk.so