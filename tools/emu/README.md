# tools/emu - run the A7R III FW 3.10 firmware and our menu module in QEMU (no camera)

Runs the real Sony FW 3.10 updater package (`unpacked/firmware.tar_unpacked`, never modified; a copy is used) in the `sony-a7m3` QEMU machine
of https://github.com/AlphaPrism-dev/prism-research (MIT) inside WSL2 Ubuntu, installs our module chain into a COPY of the emulated disk and tests the
UI with injected keys and screenshots. Verified 2026-12-10: stock menu opens (`MENU`), our v7 quick page replaces it, Down/Right move the selection, `MENU` closes it.

## Run a test (everything below runs in WSL as user a7r3; from PowerShell prefix with `wsl.exe -d Ubuntu -u a7r3 --`)
    python3 ~/a7r3proj/tools/emu/run_ui_test.py test        # ~1 min, PASS/FAIL + PNGs in dumps/emu/shots/test-*/
    python3 ~/a7r3proj/tools/emu/run_ui_test.py keys m down down right   # resume the snapshot, press keys, screenshot after each
`~/a7r3proj` is a space-free symlink to the project root; ~/emu holds all emulator state (images, snapshots, run dirs with serial.log).

## One-time setup (about 10 minutes, see dumps/emu/STATUS.md for the history)
1. `wsl --install -d Ubuntu` (user installs it, never share the Linux password; package installs go through `wsl.exe -d Ubuntu -u root -- bash tools/emu/setup_apt.sh`).
2. `ln -s "/mnt/c/Claude document/a7r3_fw_v310" ~/a7r3proj; bash tools/emu/setup_qemu.sh` (sparse clone of prism-research, QEMU v11.1.3 + Sony overlay, build).
3. `bash tools/emu/build_inputs.sh` (copies the package, runs `tools.research.qemu_packaged_inputs --body ilce_7m3` -> ~/emu/inputs-a7m3; the builder accepts our package as is).
4. `python3 tools/emu/mkrun_a7r3.py` (run-a7r3.sh = repo run.sh + our av-cam/kernel hash pair, run.sh refuses unknown pairs), `bash tools/emu/extract_ulogio.sh` (ulogio.bin from OUR camera backup).
5. `bash tools/emu/make_v7_inputs.sh` (installs libIMDB ext, owner, menu module gfx20, providers, touch runtime into the copy of nflasha15 and /tmp/profile into nflasha10).
6. `python3 tools/emu/run_ui_test.py snapshot` (cold boot, wait for the module chain, savevm; later runs resume it in seconds).

## Test another module build
    MENU=/path/to/liba7r_menu_product_v21.so bash tools/emu/make_v7_inputs.sh inputs-new
    python3 tools/emu/run_ui_test.py snapshot --data inputs-new --name new && python3 tools/emu/run_ui_test.py test --name new
`OWNER=` replaces the startup owner, `NOTOUCH=1` leaves out the touch runtime. The module's flight recorder lines reach ~/emu/run-NAME/serial.log as `EMU> T ...`.

## One command per build (since 2026-12-10)
    wsl.exe -d Ubuntu -u a7r3 -- bash /home/a7r3/a7r3proj/tools/emu/try_build.sh NAME build/ui-XXX m down right     # install the build, snapshot, press keys, shots in dumps/emu/shots/NAME
    wsl.exe -d Ubuntu -u a7r3 -- bash /home/a7r3/a7r3proj/tools/emu/try_build.sh NAME build/ui-XXX TEST            # same, then the 4-line pass/fail test
(about 5 min per build, mostly the cold boot; from Git Bash prefix `MSYS_NO_PATHCONV=1`.) The emulator can only send MENU/arrows/OK/PLAY (the front dial is not wired), so list pages are checked with an
emulator-only variant of the source whose `a7_v7_values_reset()` starts on `a7_rail = 2` (see `dumps/emu/diagbuild/native-ui-list`); `dumps/emu/diagbuild/make_*_diag.py` build the glyph / alignment / width test pages.
The screenshots show the page over the emulator's colour-bar live view, not over the real black LCD (grey text is hard to read there; use tools/preview for the real look).

## Why /tmp/profile (the one thing the camera does for us that the emulator lacks)
On the camera `/etc/profile` (= `/tmp/profile`, same vfat) starts a7r-boot-guard, which creates `/tmp/a7r3-startup-full-v14` (0700 root). Our owner writes its READY record there
(`ready_record.c` stage 2 demands mode 040700); if that fails it aborts (error 39 -> 61) and pauses the menu module, whose factory then returns NULL silently and the stock view
manager logs `toInstance failed viewId: 170`. Guest vfat is mounted with Sony `posix_attr`, so the directory must be made by the guest itself: `guest_profile.sh` does `mkdir`+`chmod 700`.
Keep that file simple: the camera's busybox 1.13 ash segfaults on foreground commands/fancier syntax in the profile (the boot then stops in Sony's exception monitor) and has no tr/grep applets.

## Limits
No touch test here (the panel `POST /touch` of rear_panel.py could feed it), settings do not persist, live view is the colour-bar test source, the emulated clock is slow (0.1-0.3x),
OFF_BY_APO1 powers the camera off after ~60 s guest time without a key. Never run anything here against the physical camera.

## Look experiments without a camera (added 2026-12-10)
- `dumps/emu/diagbuild/make_list_variant.py OUT [RAIL] [GROUP]` makes an emulator-only copy of the sources that starts on a list page (the emulator cannot send the front dial); build it with its own `scripts/build_ui_artifacts.py`, then `try_build.sh NAME BUILD_DIR m down ...`.
- `dumps/emu/diagbuild/make_replay_diag.py GRAPHICS_C SCENES_JSON OUT [LABELS]` replays `tools/preview/preview.py` scenes (scenes.json) on the real firmware font with a black backdrop, so a candidate look can be judged on the real glyphs before any product.c work (see `dumps/emu/glyphs.md`, round-2 sections).
- `run_ui_test.py keys ... wait:SECONDS` is a pseudo key: no key press, a screenshot after the wait (the guest clock runs 0.1-0.3x, a few guest seconds can take half a minute; needed for the stock-menu hand-over test).
- `tools/emu/tour_runner.py NAME OUTDIR FIRST LAST` walks the registered stock views of a tour build (`dumps/emu/diagbuild/make_tour_diag.py`): one HMP `loadvm` per name, MENU, Left/Up to skip, Right to open, screenshot per name (about 21 s each). `build/round2-views/` holds the 231 registered view names and the sheet script.

## Round 3 diagnostics (2026-12-11)
- `dumps/emu/diagbuild/make_live_diag.py OUT` - first quick cell opens with a wrong value; proves the once-a-second value refresh (trace tag `live`).
- `dumps/emu/diagbuild/make_edit_diag.py OUT SCENARIO` - drives the quick-page editor with scripted touches (the emulator has no digitizer): `pickA pickB editA editB editC`, see the docstring; it calls `v7_touch_down/up` of product.c at fixed 100 ms ticks. Trace tags: `lp` long press, `qpick`, `qedit`, `qsv` (file saved, 0x2c bytes), `qrst`; the serial relay drops some early lines, so judge by the screenshots too. Pass `m wait:30 wait:30 ... m wait:10 m wait:15` to see the table survive a close / reopen (file `/tmp/a7r_quick.bin`).
- `dumps/emu/diagbuild/make_fit_diag.py OUT` - nine items with long names / values on the quick page (font step-down check).
- `keys` timing: a key = press + 8 s real time, `wait:N` = N real seconds; the guest runs at about 0.1-0.7x, so give scripted runs 90+ s.
