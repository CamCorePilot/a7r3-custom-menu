"""验证 A7R3 实验版 qemu-vmmotor 的电容触控（QMP input-send-event abs+btn）与前拨轮探测。
1. 通过 QMP 点击顶部 tab 截取 拍摄/对焦/播放/连接/系统 列表页；
2. 实测手指长按快捷卡片 >= 0.7s 进入自定义快捷页并完成换格保存；
3. 探测 TPU ch=3/4/5 与 Sub-micro Slot-A[0x5c..0x5d] 是否触发前拨轮 0x1507004a/4b。
"""
import argparse, hashlib, json, os, re, shutil, signal, socket, subprocess as sp, sys, time
from pathlib import Path

sys.path.insert(0, "tools/emu")
import emu_ui as u


class QmpClient:
    """极简 QMP UNIX 套接字客户端，用于发送绝对坐标触控事件与查询 QOM 属性。"""

    def __init__(self, path: Path):
        self.s = socket.socket(socket.AF_UNIX)
        self.s.settimeout(10)
        self.s.connect(str(path))
        self.f = self.s.makefile("rwb", buffering=0)
        self._recv()  # greeting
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
    """tbvm105 实测固件按 0..255 线性映射至 640x480，直通换算至 QEMU abs 0..32767。"""
    ax = max(0, min(32767, int(round(x640 / 640.0 * 32767))))
    ay = max(0, min(32767, int(round(y480 / 480.0 * 32767))))
    return ax, ay


def qmp_touch(qmp: QmpClient, x640: int, y480: int, hold_wall_s: float = 0.6):
    ax, ay = px_to_abs(x640, y480)
    r1 = qmp.cmd("input-send-event", {"device": "vph", "head": 0, "events": [
        {"type": "abs", "data": {"axis": "x", "value": ax}},
        {"type": "abs", "data": {"axis": "y", "value": ay}},
        {"type": "btn", "data": {"down": True, "button": "left"}},
    ]})
    time.sleep(hold_wall_s)
    r2 = qmp.cmd("input-send-event", {"device": "vph", "head": 0, "events": [
        {"type": "abs", "data": {"axis": "x", "value": ax}},
        {"type": "abs", "data": {"axis": "y", "value": ay}},
        {"type": "btn", "data": {"down": False, "button": "left"}},
    ]})
    if "error" in r1 or "error" in r2:
        print(f"  [WARN] QMP touch error: r1={r1} r2={r2}", flush=True)


def read_from(ser: Path, start_pos: int = 0) -> str:
    if not ser.exists():
        return ""
    return ser.read_bytes()[start_pos:].decode("utf-8", errors="replace")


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


def tpu_step(tag: str, ch: int, step: int, count: int, delay: int = 150):
    s = socket.socket(socket.AF_UNIX)
    s.settimeout(4)
    s.connect(str(Path.home() / "emu" / ("run-" + tag) / "qt.sock"))
    def send(x):
        s.sendall((x + "\n").encode())
        y = s.recv(256).decode().strip()
        if not y.startswith("OK"):
            raise RuntimeError(y)
        return int(y.split()[1], 16) if " " in y else 0
    addr = hex(0xf2404014 + ch * 256)
    for _ in range(count):
        v = (send("readw " + addr) + step) & 0xffff
        send("writew " + addr + " " + hex(v))
        time.sleep(delay / 1000.0)
    s.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", default="tbvm104", nargs="?")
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
    sha = hashlib.sha256(so_dst.read_bytes()).hexdigest()
    print(f"[{args.tag}] so={args.so} sha256={sha}", flush=True)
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

        # 1) 打开菜单
        u.keys(args.tag, ("m",), 2.5)
        u.shot(args.tag, str(r / "t00_quick.png"))
        print(f"[{time.time()-t0:.1f}s] menu opened", flush=True)

        # 2) 用 QMP 绝对坐标直接点击顶栏文字正中心 (y=42) 依次切 拍摄(1)/对焦(2)/播放(3)/连接(4)/系统(5)
        # 修复后 A7_TAB_X0=1, A7_TAB_W=91, A7_TAB_H=64, TAB_Y=26 -> 文字正中心 y=42，完全避开 A7R3 顶部 y<32 硬件死区！
        tabs = [
            (1, "t01_tab_shoot.png"),
            (2, "t02_tab_focus.png"),
            (3, "t03_tab_play.png"),
            (4, "t04_tab_conn.png"),
            (5, "t05_tab_sys.png"),
        ]
        for idx, fn in tabs:
            pos = serial_len(ser)
            tx = 1 + 91 * idx + 45
            qmp_touch(qmp, tx, 42, 0.8)
            time.sleep(2.5)
            u.shot(args.tag, str(r / fn))
            ev = read_from(ser, pos)
            rail_hits = re.findall(r" (?:rail|tap) [0-9a-f ]+", ev)
            print(f"[{time.time()-t0:.1f}s] tap tab {idx} ({tx},42) -> {fn} hits={len(rail_hits)}", flush=True)
            if idx == 1:
                # 在「拍摄」列表页再实测点击底部组切换右箭头 (x=520, y=412)
                qmp_touch(qmp, 520, 412, 0.8)
                time.sleep(2.5)
                u.shot(args.tag, str(r / "t01b_tab_shoot_grp2.png"))

        # 点回 tab 0(快捷页) 文字正中心 (46, 42)
        qmp_touch(qmp, 46, 42, 0.8)
        time.sleep(2.5)
        u.shot(args.tag, str(r / "t06_back_quick.png"))

        # 3) 实测手指长按第 1 格卡片 (x=110, y=115) >= 0.7s guest 触发自定义快捷页（顶栏最左应变为橙色「取消」）
        pos_lp = serial_len(ser)
        qmp_touch(qmp, 110, 115, 3.8)
        time.sleep(2.5)
        u.shot(args.tag, str(r / "t07_longpress.png"))
        lp_ev = read_from(ser, pos_lp)
        print(f"[{time.time()-t0:.1f}s] longpress lp/qpick hits: {re.findall(r' (?:lp|qpick|tap) [0-9a-f ]+', lp_ev)[:6]}", flush=True)
        # 3a) 先验证点顶栏「取消」(46, 42) 能立即退出换格模式 (qcan)
        if "qpick" in lp_ev:
            pos_can = serial_len(ser)
            qmp_touch(qmp, 46, 42, 0.8)
            time.sleep(2.5)
            can_ev = read_from(ser, pos_can)
            print(f"[{time.time()-t0:.1f}s] tap cancel (46,42) -> {re.findall(r' (?:qcan|rail) [0-9a-f ]+', can_ev)[:4]}", flush=True)
            # 3b) 再次长按第 1 格卡片并点选第 2 行「ISO」(200, 130) 完成换格落盘！
            qmp_touch(qmp, 110, 115, 3.8)
            time.sleep(2.5)
            qmp_touch(qmp, 200, 130, 0.8)
            time.sleep(2.5)
            u.shot(args.tag, str(r / "t08_after_qedit.png"))
            print(f"[{time.time()-t0:.1f}s] quick edit pick tapped", flush=True)

        # 4) 验证全部三个物理拨轮（TPU ch=0 控制转盘 [ ] / ch=1 后拨轮 ; ' / ch=2 前拨轮 , .）
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(4)
        s.connect(str(r / "qt.sock"))
        def qt(cmd):
            s.sendall((cmd + "\n").encode())
            return s.recv(256).decode().strip()
        for ch in range(6):
            cnt = qt(f"readw {hex(0xf2404014 + ch * 0x100)}")
            run = qt(f"readw {hex(0xf240402c + ch * 0x100)}")
            print(f"[{time.time()-t0:.1f}s] TPU ch={ch}: cnt={cnt} run={run}", flush=True)
        s.close()

        # 4a) 控制转盘 (ch=0: ] / [)
        pos_d = serial_len(ser)
        u.keys(args.tag, ("bracket_right", "bracket_left"), 1.2)
        time.sleep(2.0)
        ev = read_from(ser, pos_d)
        print(f"[{time.time()-t0:.1f}s] CTRL wheel (]/[) -> {re.findall(r' key [0-9a-f]+ [0-9a-f]+', ev)[:6]}", flush=True)

        # 4b) 后拨轮 (ch=1: ' / ;)
        pos_d = serial_len(ser)
        u.keys(args.tag, ("apostrophe", "semicolon"), 1.2)
        time.sleep(2.0)
        ev = read_from(ser, pos_d)
        print(f"[{time.time()-t0:.1f}s] REAR dial ('/;) -> {re.findall(r' key [0-9a-f]+ [0-9a-f]+', ev)[:6]}", flush=True)

        # 4c) 前拨轮 (ch=2: . / ,) — 预期在菜单内直接切换顶栏 tab！
        pos_d = serial_len(ser)
        u.keys(args.tag, ("dot",), 1.5)
        time.sleep(2.5)
        u.shot(args.tag, str(r / "d01_fdial_dot.png"))
        ev_dot = read_from(ser, pos_d)
        print(f"[{time.time()-t0:.1f}s] FRONT dial (.) -> {re.findall(r' (?:key|rail) [0-9a-f]+ [0-9a-f]+', ev_dot)[:6]}", flush=True)

        pos_d = serial_len(ser)
        u.keys(args.tag, ("comma",), 1.5)
        time.sleep(2.5)
        u.shot(args.tag, str(r / "d02_fdial_comma.png"))
        ev_com = read_from(ser, pos_d)
        print(f"[{time.time()-t0:.1f}s] FRONT dial (,) -> {re.findall(r' (?:key|rail) [0-9a-f]+ [0-9a-f]+', ev_com)[:6]}", flush=True)

        if "1507004" not in (ev_dot + ev_com):
            # 若 ±4 不够 CTpuRingDial 分辨率，补测更大步幅 ±32
            pos_d = serial_len(ser)
            tpu_step(args.tag, 2, 32, 4, 250)
            time.sleep(2.5)
            u.shot(args.tag, str(r / "d03_fdial_step32.png"))
            ev_big = read_from(ser, pos_d)
            print(f"[{time.time()-t0:.1f}s] FRONT dial ch=2 (+32x4) -> {re.findall(r' (?:key|rail) [0-9a-f]+ [0-9a-f]+', ev_big)[:8]}", flush=True)

        # 查询触控 QOM 遥测
        for prop in ("touch-events", "touch-bursts", "touch-x", "touch-y"):
            res = qmp.cmd("qom-get", {"path": "/machine/cxd90045-touch", "property": prop})
            print(f"  QOM {prop} = {res.get('return')}", flush=True)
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
    print(f"[{args.tag}] DONE elapsed={time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
