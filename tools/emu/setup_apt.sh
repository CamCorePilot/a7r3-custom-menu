#!/bin/bash
# Stage 0a. Run as root through `wsl.exe -u root` (no password needed).
# QEMU build deps from README L12-17, plus dosfstools+mtools because
# tools.research.qemu_packaged_inputs needs mkfs.fat and mcopy.
set -euo pipefail
L=/home/a7r3/emu-logs
exec >> "$L/apt.log" 2>&1
echo "[$(date +%T)] apt start"
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a
apt-get update
apt-get install -y build-essential git meson ninja-build pkg-config \
  libglib2.0-dev libpixman-1-dev libfdt-dev zlib1g-dev python3-venv \
  python3-tomli libsdl2-dev dosfstools mtools
echo "[$(date +%T)] apt done"
