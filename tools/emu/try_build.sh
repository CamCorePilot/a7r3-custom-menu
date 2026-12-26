#!/bin/bash
# Install a menu module build into a fresh emulator input set, snapshot it and press keys (or run the standard test). Run inside WSL as a7r3.
# usage: try_build.sh NAME BUILD_DIR KEY...      (screenshots in dumps/emu/shots/NAME, serial log in ~/emu/run-*/serial.log)
#        try_build.sh NAME BUILD_DIR TEST        (the standard pass/fail test instead of free keys)
set -euo pipefail
NAME=$1; B=$2; shift 2
P=$HOME/a7r3proj
rm -rf "$HOME/emu/inputs-$NAME" "$HOME/emu/snap/$NAME.qcow2" "$HOME/emu/snap/$NAME.json" "$P/dumps/emu/shots/$NAME"
MENU=$P/$B/liba7r_menu_product_v21.so bash "$P/tools/emu/make_v7_inputs.sh" "inputs-$NAME"
python3 "$P/tools/emu/run_ui_test.py" snapshot --data "inputs-$NAME" --name "$NAME"
if [ "${1:-}" = TEST ]; then
  python3 "$P/tools/emu/run_ui_test.py" test --name "$NAME" --out "$P/dumps/emu/shots/$NAME"
else
  python3 "$P/tools/emu/run_ui_test.py" keys --name "$NAME" --out "$P/dumps/emu/shots/$NAME" "$@"
fi
