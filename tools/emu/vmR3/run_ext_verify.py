"""4 项实战组合增强离线 QEMU 全链路验收脚本 (tbvm122)。
1. 满页 7 档硬件胶片 LUT（黑白Acros / 经典负片 SRAM 写入确认）；
2. 场景预设（一键星空模式 -> 扫街人文安全复位 + 3秒中文回显）；
3. 焦点记忆（对焦->手动辅助：记焦点A + 回焦点A 闭环确认）；
4. B门模式 = HDR 3张（基准 4s -> 仅按 1 次快门，全自动连拍 1s -> 4s -> 16s 并 tbhdr 3 完美收工！）。
"""
import argparse, hashlib, json, os, re, shutil, signal, socket, subprocess as sp, sys, time
from pathlib import Path

sys.path.insert(0, "tools/emu")
import emu_ui as u


class QmpClient:
    def __init__(self, path: Path):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.settimeout(10)
        self.s.connect(str(path))
        self.f = self.s.makefile("rwb", buffering=0)
        self._recv()
        self.cmd("qmp_capabilities")

    def _recv(self):
        while True:
            line = self.f.readline()
            if not line:
                raise EOFError("QMP closed")
            msg = json.loads(line.decode("utf-8"))
            if "event" not in msg:
                return msg

    def cmd(self, execute: str, arguments=None):
        req = {"execute": execute}
        if arguments is not None:
            req["arguments"] = arguments
        self.f.write((json.dumps(req) + "\n").encode("utf-8"))
        return self._recv()

    def close(self):
        try:
            self.f.close()
            self.s.close()
        except Exception:
            pass


def qmp_touch(qmp: QmpClient, x640: int, y480: int, hold_wall_s: float = 0.7):
    ax = max(0, min(32767, int(round(x640 / 640.0 * 32767))))
    ay = max(0, min(32767, int(round(y480 / 480.0 * 32767))))
    qmp.cmd("input-send-event", {"device": "vph", "head": 0, "events": [
        {"type": "abs", "data": {"axis": "x", "value": ax}},
        {"type": "abs", "data": {"axis": "y", "value": ay}},
        {"type": "btn", "data": {"down": True, "button": "left"}},
    ]})
    time.sleep(hold_wall_s)
    qmp.cmd("input-send-event", {"device": "vph", "head": 0, "events": [
        {"type": "abs", "data": {"axis": "x", "value": ax}},
        {"type": "abs", "data": {"axis": "y", "value": ay}},
        {"type": "btn", "data": {"down": False, "button": "left"}},
    ]})


def read_from(ser: Path, start_pos: int = 0) -> str:
    return ser.read_bytes()[start_pos:].decode("utf-8", errors="replace") if ser.exists() else ""


def serial_len(ser: Path) -> int:
    return ser.stat().st_size if ser.exists() else 0


def wait_serial(ser: Path, pattern: str, limit: int = 360, start_pos: int = 0) -> str:
    t0 = time.time()
    while time.time() - t0 < limit:
        if ser.exists():
            txt = read_from(ser, start_pos)
            if re.search(pattern, txt):
                return txt
        time.sleep(0.5)
    raise RuntimeError(f"timeout waiting for {pattern}")


def tap_tab(qmp: QmpClient, idx: int):
    qmp_touch(qmp, 1 + 91 * idx + 45, 42, 0.8)
    time.sleep(2.4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", default="tbvm122", nargs="?")
    ap.add_argument("--so", default="build/vmR3/check/liba7r_menu_product_v21.so")
    args = ap.parse_args()

    h = Path.home()
    e = h / "emu"
    r = e / ("run-" + args.tag)
    shutil.rmtree(r, ignore_errors=True)
    shutil.rmtree(e / ("inputs-" + args.tag), ignore_errors=True)
    r.mkdir()
    (r / "work").mkdir()

    so_dst = e / "probe_module" / (args.tag + ".so")
    shutil.copyfile(args.so, so_dst)
    print(f"[{args.tag}] so={args.so} sha256={hashlib.sha256(so_dst.read_bytes()).hexdigest()}", flush=True)
    sp.run(["bash", "tools/emu/make_v7_inputs.sh", "inputs-" + args.tag],
           env=dict(os.environ, MENU=str(so_dst)), check=True)
    pr = r / "profile"
    pr.write_text(Path("tools/emu/guest_profile.sh").read_text().replace("tail -n 14", "tail -n 300"))
    sp.run(["mcopy", "-o", "-i", str(e / ("inputs-" + args.tag) / "emmc.img") + "@@188743680",
            str(pr), "::profile"], check=True)

    q = h / "prism-research/emulators/qemu-a6400"
    script = q / ("vm-" + args.tag + ".sh")
    script.write_text((q / "run-a7r3.sh").read_text().replace("$Q/build/qemu-system-arm", "$Q/build/qemu-vmmotor"))
    card = r / "card.img"
    sp.run(["cp", "--sparse=always", e / "run-fx241/card.img", card], check=True)

    env = dict(
        os.environ,
        A6400_PACKAGED_DATA_DIR=str(e / ("inputs-" + args.tag)),
        RECIPE="ilce_7m3",
        RUN_DIR=str(r / "work"),
        SERIAL="file:" + str(r / "serial.log"),
        TIMEOUT="1500",
        EMOUNT_LENS="fe50f18",
        PCIE_CARD_READER="0",
        TOUCHSCREEN="1",
        QEMU_EXTRA=(
            f"-drive if=none,id=a6400-sd,file={card},format=raw "
            f"-qtest unix:{r}/qt.sock,server=on,wait=off -qtest-log /dev/null "
            f"-icount shift=1,sleep=on -monitor unix:{r}/hmp.sock,server,nowait "
            f"-qmp unix:{r}/qmp.sock,server,nowait "
            f"-d unimp -D {r}/unimp.log"
        ),
    )
    for k in list(env):
        if k.startswith(("RM3_", "VM_")) or k == "QODER_2623_CLEAR":
            env.pop(k)
    env.update(
        RM3_FOCUSLOG="1", RM3_LENSLOG="1", RM3_HS="1", RM3_WIRE="1",
        RM3_TOUCH="1", RM3_TOUCHLOG="1",
        SUBMICRO_LENS_POWER="1",
        VM_ENCODER="1", VM_SCALE="4", VM_LIMIT="1",
        VM_SYNC_SEQ="3", VM_DIST="1", VM_DIST_BASE="288",
        VM_DIST_DIV="1", VM_DIST_F07="9",
    )

    logf = (r / "run.out").open("wb")
    boot = sp.Popen(["bash", str(script)], cwd=q, env=env, start_new_session=True, stdout=logf, stderr=sp.STDOUT)
    t0 = time.time()
    ser = r / "serial.log"
    qmp = None
    try:
        # 严格等模块就绪 + guest >= 31s
        while time.time() - t0 < 400:
            if ser.exists():
                s = read_from(ser, 0)
                if "EMU> T " in s and re.search(r"\[\s*(?:3[1-9]|[4-9]\d)\.", s):
                    break
            time.sleep(0.5)
        else:
            raise RuntimeError("boot timeout")
        print(f"[{time.time()-t0:.1f}s] booted past 31s", flush=True)
        qmp = QmpClient(r / "qmp.sock")

        pos = serial_len(ser)
        u.keys(args.tag, ("m",), 2.5)
        wait_serial(ser, r" copen ", 40, pos)
        time.sleep(2.0)

        # === 1) 满页 7 档硬件胶片 LUT ===
        # 从 q0 -> up(q6) -> right(q7 硬件LUT色彩) -> ret
        u.keys(args.tag, ("up", "right", "ret"), 1.2)
        time.sleep(1.2)
        u.shot(args.tag, str(r / "ext_01_lut7.png"))
        # 选 黑白Acros(idx=4: down x4 + ret)
        pos = serial_len(ser)
        u.keys(args.tag, ("down", "down", "down", "down", "ret"), 0.7)
        wait_serial(ser, r" lutmo 00000004 ", 30, pos)
        # 选 经典负片(idx=5: ret -> down + ret)
        pos = serial_len(ser)
        u.keys(args.tag, ("ret", "down", "ret"), 0.9)
        wait_serial(ser, r" lutmo 00000005 ", 30, pos)
        # 归原厂(ret -> up x5 -> ret)
        pos = serial_len(ser)
        u.keys(args.tag, ("ret", "up", "up", "up", "up", "up", "ret"), 0.7)
        wait_serial(ser, r" lutmo 00000000 ", 30, pos)
        print(f"[{time.time()-t0:.1f}s] 7-slot Film LUT (Acros + Classic Chrome) verified!", flush=True)

        # === 2) 场景预设（拍摄 -> 驱动 -> 第 7 行 idx=23 场景预设） ===
        tap_tab(qmp, 1)  # 拍摄
        u.keys(args.tag, ("right",), 1.5)  # 驱动组 (11项: 0..5=景深步幅, 6=场景预设)
        time.sleep(1.2)
        u.keys(args.tag, ("down", "down", "down", "down", "down", "down"), 0.7)
        time.sleep(1.0)
        u.keys(args.tag, ("ret",), 1.5)
        time.sleep(1.0)
        u.shot(args.tag, str(r / "ext_02_scene_pick.png"))
        # 选 星空模式 (opt=1: down + ret)
        pos = serial_len(ser)
        u.keys(args.tag, ("down", "ret"), 1.0)
        wait_serial(ser, r" scngo 00000001 ", 30, pos)
        time.sleep(0.8)
        u.shot(args.tag, str(r / "ext_03_scene_astro_toast.png"))
        # 再选 扫街人文 (opt=3: ret -> down x3 + ret) 验安全一键复位
        pos = serial_len(ser)
        u.keys(args.tag, ("ret", "down", "down", "down", "ret"), 0.8)
        wait_serial(ser, r" scngo 00000003 ", 30, pos)
        wait_serial(ser, r" lutmo 00000000 ", 30, pos)
        print(f"[{time.time()-t0:.1f}s] Scene preset (星空 -> 扫街) verified!", flush=True)

        # === 3) 焦点记忆（对焦 -> 手动辅助 -> 第 7 行 idx=129 焦点记忆） ===
        tap_tab(qmp, 2)  # 对焦 (4组: 0..3=手动辅助 -> left 一次直达手动辅助)
        u.keys(args.tag, ("left",), 1.5)
        time.sleep(1.2)
        # 手动辅助共 7 项，up 一次环绕直达末行「焦点记忆」！
        u.keys(args.tag, ("up", "ret"), 1.2)
        time.sleep(1.0)
        u.shot(args.tag, str(r / "ext_04_fmem_pick.png"))
        # 选 记焦点A (opt=1: down + ret)
        pos = serial_len(ser)
        u.keys(args.tag, ("down", "ret"), 1.0)
        wait_serial(ser, r" fmsv 00000000 ", 30, pos)
        time.sleep(0.8)
        u.shot(args.tag, str(r / "ext_05_fmem_saved.png"))
        # 选 回焦点A (opt=2: ret -> down x2 + ret)
        pos = serial_len(ser)
        u.keys(args.tag, ("ret", "down", "down", "ret"), 0.9)
        wait_serial(ser, r" fmdone 00000001 ", 30, pos)
        print(f"[{time.time()-t0:.1f}s] Focus memory A save + recall verified!", flush=True)

        # === 4) B门模式 = HDR 3张（基准 4s -> 1s -> 4s -> 16s 自动 3 连拍！） ===
        tap_tab(qmp, 5)  # 系统 -> 按键与Fn -> 转盘设置(第6行 down x5)
        u.keys(args.tag, ("down", "down", "down", "down", "down"), 0.7)
        pos = serial_len(ser)
        u.keys(args.tag, ("ret",), 1.5)
        wait_serial(ser, r" pmw 000000b4 00000090 ", 30, pos)  # idx=180(0xb4), pm=144(0x90)
        # 切 系统 -> B门定时 (left x2)
        u.keys(args.tag, ("left", "left"), 1.0)
        time.sleep(1.2)
        # row0=定时B门, row1=自定义秒数(设为 4秒 idx=3), row2=B门模式(设为 HDR 3张 idx=3)
        u.keys(args.tag, ("down", "ret"), 1.0)
        u.keys(args.tag, ("down", "down", "down", "ret"), 0.7)  # 4秒
        time.sleep(0.8)
        u.keys(args.tag, ("down", "ret"), 1.0)
        time.sleep(0.8)
        u.shot(args.tag, str(r / "ext_06_bulb_mode_pick.png"))
        pos = serial_len(ser)
        u.keys(args.tag, ("down", "down", "down", "ret"), 0.7)  # HDR 3张 (opt=3)
        wait_serial(ser, r" tbcont 00000003 ", 30, pos)
        print(f"[{time.time()-t0:.1f}s] B门模式=HDR 3张, 自定义=4秒", flush=True)

        # 退出菜单拨快门到 BULB
        u.keys(args.tag, ("m",), 2.0)
        time.sleep(3.5)
        sp.run([sys.executable, "build/vmR3/wheel.py", args.tag, "1,-4,17,270"], check=True)
        time.sleep(5.0)

        # 重开菜单 -> 快捷页 q5(定时B门) -> 打开选项页截「HDR3张(T/4·T·4T) · 自定义 4s」
        pos = serial_len(ser)
        u.keys(args.tag, ("m",), 2.0)
        wait_serial(ser, r" copen ", 40, pos)
        time.sleep(1.5)
        # 从 q0 -> down(q3) -> left(q5 定时B门) -> ret
        u.keys(args.tag, ("down", "left", "ret"), 1.0)
        time.sleep(1.2)
        u.shot(args.tag, str(r / "ext_07_tb_hdr_hint.png"))
        # 选 自定义 (up 环绕至末项 idx=9 + ret)：基准 4s -> 首张布防应为 1s (0x01)！
        pos_hdr = serial_len(ser)
        u.keys(args.tag, ("up", "ret"), 1.2)
        wait_serial(ser, r" tbm 00000009 00000002 00000001 ", 30, pos_hdr)
        print(f"[{time.time()-t0:.1f}s] HDR #1 (1s) armed! Exiting menu and pressing shutter ONCE", flush=True)
        u.keys(args.tag, ("m",), 2.0)
        time.sleep(3.0)

        # 仅按 1 次快门，等待整组 HDR 3 张 (1s -> 4s -> 16s) 自动拍完并出现 tbhdr 00000003！
        u.keys(args.tag, ("spc:150",), 2.0)
        wait_serial(ser, r" tbhdr 00000003 ", 420, pos_hdr)
        hdr_log = read_from(ser, pos_hdr)
        print(f"[{time.time()-t0:.1f}s] HDR 3-SHOT FULL AUTO SEQUENCE COMPLETED!", flush=True)
        for pat in ("tbm", "tbpr", "tbrearm", "tbhdr"):
            hits = sorted(set(re.findall(rf"T\s+\d+\.\d+\s+{pat} [0-9a-f ]+", hdr_log)))
            print(f"  {pat} ({len(hits)}): {hits}", flush=True)
    finally:
        if qmp:
            qmp.close()
        try:
            os.killpg(boot.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        sp.run(["pkill", "-9", "-x", "qemu-vmmotor"], check=False)
        try:
            boot.wait(timeout=5)
        except Exception:
            pass
        time.sleep(1)
        for sock in ("hmp.sock", "qt.sock", "qmp.sock"):
            (r / sock).unlink(missing_ok=True)
        logf.close()

    print(f"[{args.tag}] EXT VERIFY DONE elapsed={time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
