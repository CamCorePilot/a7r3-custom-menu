$ErrorActionPreference='Stop'
Push-Location (Join-Path $PSScriptRoot '../..')
try {
.\.venv\Scripts\python.exe src/v82/scripts/build_ui_artifacts.py --fw-root unpacked/firmware.tar_unpacked/0700_part_image/dev/nflasha7_unpacked --zig tools/zig/zig-x86_64-windows-0.17.1/zig.exe --out-dir build/vmR3/check --define A7_LUT_MENU --define LB_RESIDENT --define LB_WATCH --define A7_DOF_SWH --define DS_ARG1=4 --define DS_REPS=1u --define DS_WAIT2_TICKS=0u --define DS_S1_TICKS=1u --define A7_WIFI5G --define A7_BULB14 --define A7_DOF_CAMNAME --define A7_TIMED_BULB
if($LASTEXITCODE){throw 'ARM build failed'}
wsl bash -lc 'python3 src/v82/tests/run_all_tests.py > build/vmR3/check/tests.log 2>&1'
if($LASTEXITCODE){throw 'host suite failed'}
$z=(Get-ChildItem tools/zig/*/zig.exe)[0].FullName
$m='src/v82/menu-ui'
$s='../a7r3-dof-filename-lab/supervisor'
$f='build/vmR3/check/gate'
$cc=@('cc','-std=c11','-O1','-I',$m,"$s/harness.c","$m/dof_name.c","$m/dof_menu.c","$m/capture_gate.c",'src/v82/tests/test_capture.c')
& $z @cc -o "$f.exe"
if($LASTEXITCODE){throw 'test build failed'}
& "./$f.exe"
if($LASTEXITCODE){throw "case $LASTEXITCODE"}
& $z @cc -target arm-freestanding-eabi -mcpu=cortex_a15+strict_align -mfloat-abi=soft -ffreestanding -fno-stack-protector -nostdlib -DARM_TEST -T "$s/arm.ld" -o "$f.elf"
if($LASTEXITCODE){throw 'test build failed'}
$h=(Get-FileHash "$f.elf").Hash.ToLower()
wsl python3 "$s/qemu_check.py" "$f.elf" $h
if($LASTEXITCODE){throw 'ARM suite failed'}
} finally {Pop-Location}

