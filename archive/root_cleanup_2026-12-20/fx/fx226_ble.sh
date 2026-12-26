#!/bin/bash
# fx226: native NEAR/FAR BLE key pipe experiment runner.
# Copy of review_20261216/qoder_focus_cyc.sh with a single change:
# RM3_BLE_PIPE export to ~/emu/fx226.kfifo instead of unsetting it.
set -eu
cd ~/a7r3proj
name=${1:?new run name}
[[ $name =~ ^[a-zA-Z0-9_-]+$ ]]
run=$HOME/emu/run-$name
mkdir "$run"
export RM3_HS=1
export DUAL=1 RM3_WIRE=1 RM3_LENSLOG=1
unset PREP
export RM3_BLE_PIPE=$HOME/emu/fx226.kfifo
[[ -p $RM3_BLE_PIPE ]] || mkfifo "$RM3_BLE_PIPE"
export RM3_CYCLIC=1
export DATADIR=${FX_INPUTS:-inputs-feaudit16} EMOUNT_LENS=fe50f18 SUBMICRO_LENS_POWER=1
export STILL_CAPTURE=1 ZMA1_STARTUP=1 ZMA1_JPEG_FILL=1 ZMA1_JPEG_DECODE=1 CAIF_CAPTURE_SYNC=1 NFC_RFDET_IDLE=1
export PCIE_SD0=$run/card.img
export A6400_QEMU_DIR=$HOME/emu/rm3lab RM3_SINGLE_PCI=1
truncate -s 4G "$PCIE_SD0"
echo '2048,,c' | sfdisk -q "$PCIE_SD0"
mkfs.fat -s 64 --offset=2048 -h 2048 -F 32 "$PCIE_SD0"
if [[ ${PREP:-0} = 1 ]]; then
 mmd -i "$PCIE_SD0@@1048576" ::DCIM ::PRIVATE ::AVF_INFO
 mattrib -i "$PCIE_SD0@@1048576" +h +s ::AVF_INFO
fi
if [[ ${DUAL:-0} = 1 ]]; then
 cp --sparse=always "$PCIE_SD0" "$run/local.img"
fi
sed 's|QEMU_EXTRA="|QEMU_EXTRA="-trace sdcard_*_block -trace sdhci_error -global cxd90045-campig.iif1-model=on |' tools/emu/boot.sh > "$run/boot.sh"
if [[ ${DUAL:-0} = 1 ]]; then
 sed -i "s|QEMU_EXTRA=\"|QEMU_EXTRA=\"-drive if=none,id=a6400-sd,file=$run/local.img,format=raw |" "$run/boot.sh"
fi
if [[ -n ${QODER_PLUGIN:-} ]]; then
 sed -i "s|QEMU_EXTRA=\"|QEMU_EXTRA=\"-plugin $QODER_PLUGIN |" "$run/boot.sh"
fi
if [[ -n ${QODER_PLUGIN2:-} ]]; then
 sed -i "s|QEMU_EXTRA=\"|QEMU_EXTRA=\"-plugin $QODER_PLUGIN2 |" "$run/boot.sh"
fi
if [[ -n ${QODER_GDB:-} ]]; then
 sed -i "s|QEMU_EXTRA=\"|QEMU_EXTRA=\"-gdb tcp:127.0.0.1:$QODER_GDB |" "$run/boot.sh"
fi
export EXTRA="${EXTRA:+$EXTRA }norandmaps"
bash "$run/boot.sh" "$name" 1800
