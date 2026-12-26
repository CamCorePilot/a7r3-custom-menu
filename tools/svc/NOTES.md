# NOTES

## Assumptions (unverifiable without hardware / pmca-console)
- EOL = b"\n" for the terminal line ending (task says to flag it; not verified against a real camera).
- `authenticate()` branches on driver.getId()[1] == 0x0336, so VID/PID must come from the path — winusb_backend does this (L120-121).
- pmca-console exits 0 on success; bind waits for Service==WINUSB + WinUsbBackend opens (poll every 0.5 s, up to timeout).
- The terminal echoes typed text; markers are written as B""EG_<n> / E""ND_<n> so the plain BEG_/END_ strings only match real output. Commands containing literal "BEG_<n>"/"END_<n>" are refused (ValueError).
- `run()` drains pending terminal output before sending (two consecutive empty reads); readTerminal returns b"" after 100 ms of silence.
- push writes via cam.writeFile(remote, data) and returns len(data); pull uses cam.readFile + .part + os.replace.
- The daemon lock file is removed on exit (clean quit / Ctrl+C / FATAL); a crashed daemon leaves a stale lock — delete it manually if needed.
- `status` reports only whether the service-mode instance is bound, not camera state.
- winusb_backend's endpoint mapping and policy enum are unverified (see review_winusb.md); bind/attach may fail on this machine until those are confirmed against a real device.

## How to run the tests
`python out\test_offline.py`  (unittest, no hardware, no pmca-console, no registry writes)

## Read-only backup property read
`bkr <id>` in cmds.txt (or `Senser.bkr(id)`) reads one backup property via `readBackup` (decimal or 0x id).
It is the only backup accessor on `Senser`; write/save/delete stay banned by `test_offline.py`.
`backup_table.py` decodes the 0x20008 "BIN!" table and diffs live dumps against `dumps/s1/backup_20008_orig.json`.

## Open questions
- Exact WinUSB pipe/endpoint mapping and policy enum values — unverified; see review_winusb.md.
- Whether `authenticate()` should be skipped when the camera is already authenticated (attach(authenticate=False) exists but is not used by default).
