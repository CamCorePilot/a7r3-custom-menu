"""第二批 P1 实战核心 3 项 + P0 两处微调离线 QEMU 完整验收脚本 (tbvm111)。
1. 默认快捷页 9 格 + 无缝全屏 Scrim + 初始引导提示；
2. 定时 B 门分钟换算 + 去掉选项页双 ▼ + 补截非 M/BULB 3 秒拦截 toast；
3. 自定义秒数 33 档（5 页直达 600秒(10分)）；
4. 景深步幅（精细2/标准4/大幅6）+ 反向长按（qe_mode=2）；
5. 自定义快门音 5.4s 真超时（audw -> audt）与底栏回显；
6. 景深合成「向远3张」+ 大幅(6) 真实连拍落盘（4 张，跳过近端支路并闭环归位）。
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


def px_to_abs(x640: int, y480: int):
    return (
        max(0, min(32767, int(round(x640 / 640.0 * 32767)))),
        max(0, min(32767, int(round(y480 / 480.0 * 32767)))),
    )


def qmp_touch(qmp: QmpClient, x640: int, y480: int, hold_wall_s: float = 0.7):
    ax, ay = px_to_abs(x640, y480)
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
    qmp_touch(qmp, 1 + 91 * idx + 45, 42, 0.7)
    time.sleep(2.2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", default="tbvm111", nargs="?")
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
        wait_serial(ser, r"\[\s*(?:3[1-9]|[4-9]\d)\.", 360)
        print(f"[{time.time()-t0:.1f}s] booted past 31s", flush=True)
        qmp = QmpClient(r / "qmp.sock")

        # 1) 打开菜单：等 copen 确保画完再截默认快捷页（9格+无缝Scrim+引导提示）
        pos0 = serial_len(ser)
        u.keys(args.tag, ("m",), 2.5)
        wait_serial(ser, r" copen ", 30, pos0)
        time.sleep(2.5)
        u.shot(args.tag, str(r / "p1_01_quick_new9.png"))
        print(f"[{time.time()-t0:.1f}s] shot p1_01_quick_new9", flush=True)

        # 2) 定时B门（新默认快捷页 q5 = col2,row1）：点进选项页看分钟换算 & 无双 ▼，再选 45秒 截 3 秒 toast
        qmp_touch(qmp, 510, 220, 0.7)
        time.sleep(1.5)
        u.keys(args.tag, ("ret",), 1.8)
        time.sleep(1.2)
        u.shot(args.tag, str(r / "p1_02_tb_pick_minutes.png"))
        pos_tb = serial_len(ser)
        u.keys(args.tag, ("down",), 1.0)
        u.keys(args.tag, ("ret",), 0.8)
        wait_serial(ser, r" tbe ", 20, pos_tb)
        time.sleep(0.5)
        u.shot(args.tag, str(r / "p1_03_tb_toast.png"))
        print(f"[{time.time()-t0:.1f}s] shot p1_03_tb_toast", flush=True)

        # 3) 自定义秒数（新默认快捷页 q8 = col2,row2）：33 档 5 页翻完验证
        qmp_touch(qmp, 510, 325, 0.7)
        time.sleep(1.5)
        u.keys(args.tag, ("ret",), 1.8)
        time.sleep(1.0)
        u.shot(args.tag, str(r / "p1_04_custom_p1.png"))
        # 连按 4 次右键直达第 5 页（末尾 600秒(10分)）
        u.keys(args.tag, ("right", "right", "right", "right"), 0.8)
        time.sleep(1.2)
        u.shot(args.tag, str(r / "p1_05_custom_p5.png"))
        u.keys(args.tag, ("m",), 1.5)
        print(f"[{time.time()-t0:.1f}s] shot p1_05_custom_p5", flush=True)

        # 4) 拍摄 -> 驱动 组：检查 景深合成 + 景深步幅，调成「大幅(6)」，并测反向长按 (qe_mode=2)
        tap_tab(qmp, 1)  # 拍摄
        u.keys(args.tag, ("right",), 1.5)  # 驱动组（共10项：0..4 景深合成, 5 景深步幅）
        time.sleep(1.2)
        u.keys(args.tag, ("down", "down", "down", "down", "down"), 0.6)
        time.sleep(1.2)
        u.shot(args.tag, str(r / "p1_06_drive_step_row.png"))
        # 景深步幅当前是「标准(1)」，按 ret 调至「大幅(2)」
        pos_st = serial_len(ser)
        u.keys(args.tag, ("ret",), 1.5)
        wait_serial(ser, r" dsstp 00000002 00000006 ", 20, pos_st)
        print(f"[{time.time()-t0:.1f}s] dsstp set to 大幅(6)", flush=True)
        # 反向长按当前行（row 5: y = 68 + 47*5 + 23 = 326）进入 qe_mode=2 截屏，然后点取消
        qmp_touch(qmp, 260, 326, 3.8)
        time.sleep(2.0)
        u.shot(args.tag, str(r / "p1_07_reverse_qedit.png"))
        qmp_touch(qmp, 46, 42, 0.7)  # 取消
        time.sleep(1.8)

        # 5) 验证自定义快门音 ~5.4s 真超时与底栏回显
        tap_tab(qmp, 1)  # 拍摄 -> 快门与稳定（右3）-> 第 6 行 自定义快门音（下5）
        u.keys(args.tag, ("right", "right", "right"), 0.9)
        u.keys(args.tag, ("down", "down", "down", "down", "down"), 0.6)
        time.sleep(1.0)
        pos_aud = serial_len(ser)
        u.keys(args.tag, ("ret", "down", "ret"), 1.0)
        wait_serial(ser, r" audt ", 60, pos_aud)
        time.sleep(0.6)
        u.shot(args.tag, str(r / "p1_08_audio_5s_toast.png"))
        aud_log = read_from(ser, pos_aud)
        tw = re.search(r"T\s+(\d+\.\d+)\s+audw ", aud_log)
        tt = re.search(r"T\s+(\d+\.\d+)\s+audt ", aud_log)
        dt = (float(tt.group(1)) - float(tw.group(1))) if (tw and tt) else -1.0
        print(f"[{time.time()-t0:.1f}s] audio timeout guest_dt={dt:.2f}s (target ~5.4s)", flush=True)

        # 6) 回快捷页点 q3（景深合成, col0, row1 -> x=110, y=220）选「向远3张」(opt=5) 实拍落盘
        tap_tab(qmp, 0)
        qmp_touch(qmp, 110, 220, 0.7)
        time.sleep(1.5)
        u.keys(args.tag, ("ret",), 1.8)
        time.sleep(1.0)
        u.shot(args.tag, str(r / "p1_09_dof_pick8.png"))
        # 选第 6 项（idx=5 「向远3张」）：5 次 down + ret
        pos_dof = serial_len(ser)
        u.keys(args.tag, ("down", "down", "down", "down", "down"), 0.6)
        time.sleep(0.8)
        u.shot(args.tag, str(r / "p1_10_dof_far3_hl.png"))
        u.keys(args.tag, ("ret",), 1.5)
        wait_serial(ser, r" dsidle ", 60, pos_dof)
        print(f"[{time.time()-t0:.1f}s] dof far3 armed, firing center shot", flush=True)
        u.keys(args.tag, ("spc:150",), 2.0)
        wait_serial(ser, r" dsend 00000000 ", 180, pos_dof)
        time.sleep(12.0)
        dof_log = read_from(ser, pos_dof)
        print(f"[{time.time()-t0:.1f}s] DOF far3 DONE:", flush=True)
        for pat in ("dsgo", "dsctr", "dsd0", "dspos", "dssh", "dsret", "dsend"):
            hits = re.findall(rf" {pat} [0-9a-f ]+", dof_log)
            print(f"  {pat} ({len(hits)}): {hits[:6]}", flush=True)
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

    # 检查 SD 卡落盘张数
    dcim = sp.run(["mdir", "-b", "-i", str(card) + "@@1048576", "::/DCIM/100MSDCF"],
                  capture_output=True, text=True).stdout.strip().splitlines()
    print(f"[{args.tag}] SD DCIM files ({len(dcim)}): {dcim}", flush=True)
    print(f"[{args.tag}] P1 VERIFY DONE elapsed={time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
