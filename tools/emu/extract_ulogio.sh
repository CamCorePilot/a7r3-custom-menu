#!/bin/bash
# Copy /setting/ulogio.bin out of OUR OWN camera backup (dumps/backup_nand/nflasha2.img, FAT; mcopy never writes) to ~/emu/camfiles/.
# The emulated firmware needs it: without it osal_ulogio fails and every logging task blocks (run.sh comment E0525).
set -e
IMG=$HOME/a7r3proj/dumps/backup_nand/nflasha2.img
mkdir -p "$HOME/emu/camfiles"
mcopy -n -i "$IMG" ::ulogio.bin "$HOME/emu/camfiles/ulogio.bin"
sha256sum "$HOME/emu/camfiles/ulogio.bin" | cut -c1-64
