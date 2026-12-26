"""第一批 P0 收官 4 项离线 QEMU 完整验收脚本 (tbvm110)。
1. P0-1 全屏深色半透明底幕 (Scrim)：截默认快捷页、列表页、选项页、长按自定义换格页；
2. P0-2 删除空壳「回放捏合缩放」：触控点「播放」并滚至底部验证共 13 项；
3. P0-3 三处失败/拦截反馈：
   - 连接 -> Wi-Fi 5GHz提速（选 5GHz 后同步回退显示「自动」+ 底栏原因）；
   - 系统 -> B门定时 -> 定时B门（非 M/BULB 选 45秒 弹 3 秒提示）；
   - 拍摄 -> 快门与稳定 -> 自定义快门音（5 秒超时并回显结果）；
4. P0-4 景深合成中止不弹菜单：启用各2张 -> 拍第1张后在步进中按 MENU 中止 -> 截屏确认回取景。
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
    ax = max(0, min(32767, int(round(x640 / 640.0 * 32767))))
    ay = max(0, min(32767, int(round(y480 / 480.0 * 32767))))
    return ax, ay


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
    tx = 1 + 91 * idx + 45
    qmp_touch(qmp, tx, 42, 0.7)
    time.sleep(2.2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", default="tbvm110", nargs="?")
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

        # === P0-1: 全屏底幕 (Scrim) 快捷页 / 列表页 / 长按换格页 ===
        u.keys(args.tag, ("m",), 2.5)
        u.shot(args.tag, str(r / "p0_01_quick_scrim.png"))
        print(f"[{time.time()-t0:.1f}s] shot p0_01_quick_scrim", flush=True)

        # 长按第 1 格检查换格模式底幕与顶栏「取消」
        qmp_touch(qmp, 110, 115, 3.8)
        time.sleep(2.0)
        u.shot(args.tag, str(r / "p0_02_qedit_scrim.png"))
        # 点「取消」退回快捷页
        qmp_touch(qmp, 46, 42, 0.7)
        time.sleep(2.0)

        # === P0-2: 播放 -> 浏览 滚到底部确认 13/13 且无「回放捏合缩放」 ===
        tap_tab(qmp, 3)  # 播放
        u.keys(args.tag, ("up",), 1.5)  # 向上回绕直接跳到第 13/13 项（视频截图）
        time.sleep(1.0)
        u.shot(args.tag, str(r / "p0_03_play_bottom13.png"))
        print(f"[{time.time()-t0:.1f}s] shot p0_03_play_bottom13", flush=True)

        # === P0-3a: 连接 -> Wi-Fi -> Wi-Fi 5GHz提速（选 5GHz -> 自动回退「自动」+ 底栏提示） ===
        tap_tab(qmp, 4)  # 连接
        u.keys(args.tag, ("up", "ret"), 1.6)  # 第 6/6 项即 Wi-Fi 5GHz提速，打开选项页
        time.sleep(1.0)
        u.shot(args.tag, str(r / "p0_04_w5g_pick.png"))
        # 选第 2 项（强制5GHz）
        u.keys(args.tag, ("down", "ret"), 1.8)
        time.sleep(1.2)
        u.shot(args.tag, str(r / "p0_05_w5g_after_reject.png"))
        print(f"[{time.time()-t0:.1f}s] shot p0_05_w5g_after_reject", flush=True)

        # === P0-3b: 系统 -> B门定时 -> 定时B门（非 M/BULB 选 45秒 -> 3 秒底部拦截提示） ===
        tap_tab(qmp, 5)  # 系统（共 7 组：0按键与Fn..5B门定时..6景深命名，按 2 次 left 环绕至 5 B门定时）
        u.keys(args.tag, ("left", "left"), 1.2)
        time.sleep(1.2)
        u.shot(args.tag, str(r / "p0_06_sys_bulb_group.png"))
        # 打开 定时B门 选 45秒（down + ret）
        u.keys(args.tag, ("ret",), 1.5)
        u.keys(args.tag, ("down", "ret"), 1.0)
        time.sleep(0.8)  # 立即在 3s 窗口内抓屏
        u.shot(args.tag, str(r / "p0_07_tb_reject_toast.png"))
        print(f"[{time.time()-t0:.1f}s] shot p0_07_tb_reject_toast", flush=True)

        # === P0-3c: 拍摄 -> 快门与稳定 -> 自定义快门音（5 秒超时并回显结果） ===
        tap_tab(qmp, 1)  # 拍摄（组0曝光,1驱动,2画质,3快门与稳定）
        u.keys(args.tag, ("right", "right", "right"), 1.2)
        time.sleep(1.2)
        # 快门与稳定第 6 项 (idx=48) 是 自定义快门音 -> 按 5 次 down
        u.keys(args.tag, ("down", "down", "down", "down", "down"), 0.8)
        time.sleep(1.0)
        u.shot(args.tag, str(r / "p0_08_audio_row.png"))
        pos_aud = serial_len(ser)
        u.keys(args.tag, ("ret", "down", "ret"), 1.2)
        time.sleep(1.0)
        u.shot(args.tag, str(r / "p0_09_audio_pending.png"))
        # 等 5s guest 超时（icount 下 ~20s 墙钟，轮询串口直到出现 aud 终态或等满 26s）
        t_aud = time.time()
        while time.time() - t_aud < 28:
            if re.search(r"audtmo|auddone|audf|atmo", read_from(ser, pos_aud)):
                break
            time.sleep(1.0)
        time.sleep(2.0)
        u.shot(args.tag, str(r / "p0_10_audio_timeout_fb.png"))
        print(f"[{time.time()-t0:.1f}s] shot p0_10_audio_timeout_fb (waited {time.time()-t_aud:.1f}s)", flush=True)

        # === P0-4: 景深合成按 MENU 中止不弹菜单 ===
        tap_tab(qmp, 0)  # 回快捷页，移到 q8(景深合成)：q0 -> up -> left
        # 先确保在 q0，直接点 q8 卡片 (col=2, row=2 -> x=510, y=325) 两次或点一次再 ret
        qmp_touch(qmp, 510, 325, 0.7)
        time.sleep(1.5)
        u.keys(args.tag, ("ret",), 1.5)
        u.shot(args.tag, str(r / "p0_11_dof_pick.png"))
        # 选「各2张」：down + ret -> 退出菜单并开始等第一张快门
        pos_dof = serial_len(ser)
        u.keys(args.tag, ("down", "ret"), 1.5)
        wait_serial(ser, r" dsidle ", 60, pos_dof)
        print(f"[{time.time()-t0:.1f}s] dof armed, firing center shot", flush=True)
        # 按快门触发中心张，等进入步进（dscall）后立刻按 m 中止！
        u.keys(args.tag, ("spc:150",), 2.0)
        wait_serial(ser, r" dscall ", 90, pos_dof)
        print(f"[{time.time()-t0:.1f}s] dof stepping detected -> pressing MENU to abort", flush=True)
        pos_ab = serial_len(ser)
        u.keys(args.tag, ("m",), 2.0)
        wait_serial(ser, r" dsend 00000001 ", 60, pos_ab)
        time.sleep(4.0)
        u.shot(args.tag, str(r / "p0_12_after_dof_abort.png"))
        ab_log = read_from(ser, pos_ab)
        print(f"[{time.time()-t0:.1f}s] dof abort log: s1x={len(re.findall(r' s1x ', ab_log))} "
              f"cclose={len(re.findall(r' cclose ', ab_log))} dsend={re.findall(r' dsend [0-9a-f ]+', ab_log)}", flush=True)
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
    print(f"[{args.tag}] P0 VERIFY DONE elapsed={time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
