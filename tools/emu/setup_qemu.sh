#!/bin/bash
# Stage 0b. Run as the normal user (a7r3). Sparse blob-filtered clone of prism-research,
# pinned QEMU v11.1.3 + Sony overlay via the repo's own setup-qemu.sh, configure, build.
# Everything goes to ~/emu-logs; the summary is ~/emu-logs/stage0b.summary.
set -euo pipefail
L=$HOME/emu-logs
mkdir -p "$L"
exec >> "$L/stage0b.log" 2>&1
t0=$(date +%s)
ts() { echo "[$(date +%T) +$(( $(date +%s) - t0 ))s] $*"; }
trap 'ts "FAILED at line $LINENO"; echo "FAILED line $LINENO" > "$L/stage0b.summary"' ERR

ts "sparse clone"
cd "$HOME"
[ -d prism-research/.git ] || git clone --filter=blob:none --depth 1 --sparse \
  https://github.com/AlphaPrism-dev/prism-research.git prism-research
cd prism-research
git sparse-checkout set --no-cone /emulators/ /tools/research/ /tools/toolchain.json \
  /src/a6400/ /docs/ADDING_A_BIONZX_CAMERA.md /project_paths.py /pyproject.toml '/requirements*.txt'
git log -1 --format='repo HEAD %H %cs'
du -sh --exclude=.git . ; du -sh .git
R=$HOME/prism-research

ts "audit (hits only, read before running anything)"
A="$L/audit.txt"
{
  echo "## scripts we run: risky words"
  grep -nE 'curl|wget|\bnc\b|ncat|socat|sudo|rm -rf|/mnt/|powershell|cmd\.exe|\.exe\b|eval |base64|crontab|systemctl|apt(-get)? |pip3? install|ssh |scp ' \
    "$R/emulators/qemu-a6400/run.sh" "$R/emulators/qemu-a6400/setup-qemu.sh" \
    "$R/tools/research/qemu_packaged_inputs.py" | cut -c1-220 | head -80
  echo "## C overlay + patch: process spawning"
  grep -rnE 'system\(|popen\(|execv|execl|fork\(' "$R/emulators/qemu-a6400/qemu-overlay" \
    "$R/emulators/qemu-a6400/patches" | cut -c1-220 | head -40
} > "$A" 2>&1 || true
wc -l "$A"

ts "QEMU v11.1.3 source"
Q=$HOME/sony-a6400-qemu-11.1.3
if [ ! -d "$Q" ]; then
  git clone --branch v11.1.3 --depth 1 https://gitlab.com/qemu-project/qemu.git "$Q" \
    || git clone --branch v11.1.3 --depth 1 https://github.com/qemu/qemu.git "$Q"
fi
cd "$R"
bash emulators/qemu-a6400/setup-qemu.sh

ts "configure"
cd "$Q/build"
../configure --target-list=arm-softmmu --enable-sdl --disable-werror --disable-docs > "$L/configure.log" 2>&1
ts "ninja -j$(nproc)"
ninja -j"$(nproc)" qemu-system-arm qemu-img qemu-io > "$L/ninja.log" 2>&1

ts "verify"
{
  ./qemu-system-arm --version | head -1
  echo "sony machines: $(./qemu-system-arm -M help | grep -c '^sony-')"
  ./qemu-system-arm -M help | grep '^sony-'
  echo "build dir: $(du -sh "$Q/build" | cut -f1); source tree: $(du -sh --exclude=build "$Q" | cut -f1)"
  echo "OK total $(( $(date +%s) - t0 ))s"
} > "$L/stage0b.summary" 2>&1
ts "done"
