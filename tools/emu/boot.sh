#!/bin/bash
# Boot the emulated A7R III (FW 3.10 package on QEMU machine sony-a7m3) with the repo's RECIPE=ilce_7m3. Run inside WSL.
# usage: boot.sh NAME [TIMEOUT_S]    -> ~/emu/run-NAME/{serial.log,run.out,hmp.sock,work/}
# env:   DATADIR   inputs dir under ~/emu (default inputs-a7r3-v7; the stock package inputs are inputs-a7m3)
#        SNAPSHOT_OVERLAY + LOADVM   resume an HMP snapshot (see run_ui_test.py)
#        PCIE_SD0   optional SD card image; ULOGIO default = camera /setting copy from extract_ulogio.sh
NAME=${1:-run}; TMO=${2:-1800}
RUN=$HOME/emu/run-$NAME
mkdir -p "$RUN/work"
cd "$HOME/prism-research/emulators/qemu-a6400" || exit 1
export A6400_PACKAGED_DATA_DIR=$HOME/emu/${DATADIR:-inputs-a7r3-v7}
export RECIPE=ilce_7m3
export RUN_DIR=$RUN/work
export SERIAL=file:$RUN/serial.log
export TIMEOUT=$TMO
export ULOGIO=${ULOGIO-$HOME/emu/camfiles/ulogio.bin}
export QEMU_EXTRA="-icount shift=0,sleep=on -monitor unix:$RUN/hmp.sock,server,nowait"
date +%T > "$RUN/start.txt"
# run-a7r3.sh = run.sh + our (av-cam, kernel) hash pair, made by mkrun_a7r3.py
bash "${RUNSH:-run-a7r3.sh}" > "$RUN/run.out" 2>&1
echo "run rc=$? at $(date +%T)" >> "$RUN/run.out"
