set -e
for d in fx183 fx184 fx185 fx197; do
  f=~/emu/run-$d/run.out
  echo "== $d =="
  echo -n 'C06A lines: '; grep -c 'r1=0000c06a' $f || true
  grep 'r1=0000c06a' $f | head -8
  echo -n '1d BLREC count: '; grep BLREC $f | grep -w 1d | wc -l
  echo -n '2286 count: '; grep -c '00002286' $f || true
  echo -n '2287 count: '; grep -c '00002287' $f || true
done
echo '== qemu procs =='
ps aux | grep qemu-system-arm | grep -v grep | wc -l
echo '== fx198.sh =='
ls -la '/mnt/c/Codex document/a7r3_fw_v310/fx198.sh' 2>/dev/null || echo missing
cat '/mnt/c/Codex document/a7r3_fw_v310/fx198.sh' 2>/dev/null
echo '== current sha =='
sha256sum ~/emu/rm3lab/build/qemu-system-arm | cut -c1-16
