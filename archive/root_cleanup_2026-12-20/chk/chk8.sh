for n in 189 190 191 192 193 194 195 196 197 198; do
  echo "== fx$n =="
  grep -e 'R8B=' -e 'RM3_R8B' ~/a7r3proj/fx$n.sh 2>/dev/null | head -2
  grep -o 'RM3_R8B=[^ ]*' ~/emu/fx${n}_driver.log 2>/dev/null | head -2
done
