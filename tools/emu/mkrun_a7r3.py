"""Make run-a7r3.sh next to run.sh: run.sh plus ONE extra accepted (av-cam, kernel) hash pair for our A7R III 3.10 package.
run.sh refuses IDT_CAM unless the packaged av-cam + kernel match a known body. Our idt_cam.bin hash already equals the
default IDT_SHA, so only the pairing check needs the extra clause. The repo's run.sh stays untouched."""
import pathlib
import sys

d = pathlib.Path.home() / "prism-research" / "emulators" / "qemu-a6400"
src = (d / "run.sh").read_text()
anchor = (
    "            IDT_SHA=45ffdff1354dd236111572df69b63e902c3d4603e0a04016706de6b163794778\n"
    "        fi\n"
    "    fi\n"
    "    if [ \"$AVCAM_OK\" != 1 ]; then\n"
)
if src.count(anchor) != 1:
    sys.exit("anchor not found exactly once; run.sh changed upstream, adapt this script")
extra = (
    "            IDT_SHA=45ffdff1354dd236111572df69b63e902c3d4603e0a04016706de6b163794778\n"
    "        elif printf '%s  %s\\n' \\\n"
    "            35e3ff3f931fa725928ab8c7493d4b9842e1f90c3fa7b90ab4e23274256dd800 \"$AVCAM\" \\\n"
    "            4de22c8e052a1942aec48d5c1840e0550adefe9bd1a0ce59c50d472581e664c8 \"$D/nflasha3-Image\" \\\n"
    "            | sha256_check; then\n"
    "            # local addition (emu session 2026-12-10): our ILCE-7RM3 3.10 packaged av-cam + kernel;\n"
    "            # its idt_cam.bin equals the default IDT_SHA (ILCE-6400 / ILCE-7M3 one).\n"
    "            AVCAM_OK=1\n"
    "        fi\n"
    "    fi\n"
    "    if [ \"$AVCAM_OK\" != 1 ]; then\n"
)
(d / "run-a7r3.sh").write_text(src.replace(anchor, extra))
print("wrote", d / "run-a7r3.sh")
