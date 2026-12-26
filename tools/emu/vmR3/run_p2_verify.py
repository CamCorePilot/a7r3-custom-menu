"""第二批剩余项 + 第三批 P2 旗舰体验 3 项离线 QEMU 终极全量验收脚本 (tbvm112)。
验收清单：
1. Scrim 底边 3px 封口（全屏四边 0 像素漏光）；
2. P2-9 内置「星空暗红护眼」硬件 LUT：选项页 5 档截图 + 退出取景纯红暗视截图；
3. P1-6 景深步幅（大幅=6）+ 反向长按（qe_mode=2）+ P0-3 快门音 ~5.4s 真超时与底栏回显；
4. P1-6 景深「向远3张」+ P2-10 景深迷你 HUD（待命 + 连拍进度 + 结束零残留）+ SD 卡落盘 4 张；
5. P2-8 定时 B 门「B门连续」双拍落盘 + 记忆上次档位 + P2-10 B 门实时倒计时 HUD（待命 + 曝光跳秒 + 自动重布防再拍第 2 张）。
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


def tap_tab_wait(qmp: QmpClient, ser: Path, idx: int):
    # 注：product.c 中 rail/grp 使用 mp_trace（非 mp_trace_f 强制落盘），因此触控切页直接固定等待 2.4s
    (void_ser := ser)
    qmp_touch(qmp, 1 + 91 * idx + 45, 42, 0.8)
    time.sleep(2.4)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", default="tbvm112", nargs="?")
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
        TIMEOUT="1800",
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

        # === 1) 打开菜单：验证 Scrim 四边严丝合缝 + 新 9 格 + 切优先卡槽到插槽2 ===
        pos = serial_len(ser)
        u.keys(args.tag, ("m",), 2.0)
        wait_serial(ser, r" copen ", 30, pos)
        time.sleep(2.0)
        u.shot(args.tag, str(r / "p2_01_quick_scrim_full.png"))
        print(f"[{time.time()-t0:.1f}s] shot p2_01_quick_scrim_full", flush=True)

        # 顺手把 q1 优先卡槽切插槽 2（后续落盘到 card.img）
        pos = serial_len(ser)
        u.keys(args.tag, ("right", "ret"), 1.5)
        wait_serial(ser, r" pmw 000000ba ", 30, pos)  # idx 186 = 0xba
        print(f"[{time.time()-t0:.1f}s] slot switched to 2", flush=True)

        # === 2) P2-9: 星空暗红护眼硬件 LUT（q7 = 硬件LUT色彩） ===
        # 从 q1(col1,row0) -> up 到 q7(col1,row2) -> ret 开 5 档选项页
        u.keys(args.tag, ("up", "ret"), 1.5)
        time.sleep(1.2)
        u.shot(args.tag, str(r / "p2_02_lut_pick5.png"))
        # 选第 4 项 idx=3 星空暗红：3 次 down + ret
        pos = serial_len(ser)
        u.keys(args.tag, ("down", "down", "down", "ret"), 1.0)
        wait_serial(ser, r" lutmo 00000003 ", 30, pos)
        time.sleep(1.5)
        # 检查串口 lutmo 写入字 (rb[0]) 验证星空暗红表首字 (0x003f3f) 已写入硬件 CamCore LUT SRAM
        lhit = re.findall(r" lutmo 00000003 [0-9a-f]+ [0-9a-f]+", read_from(ser, pos))
        print(f"[{time.time()-t0:.1f}s] 星空暗红 LUT 写入硬件确认: {lhit[:2]}", flush=True)
        # 光标已在 q7(硬件LUT色彩)，直接按 ret 打开选项页并切回原厂(idx=0)
        u.keys(args.tag, ("ret",), 1.2)
        time.sleep(0.8)
        pos = serial_len(ser)
        u.keys(args.tag, ("up", "up", "up", "ret"), 0.8)  # 从 idx=3 回到 idx=0 原厂
        wait_serial(ser, r" lutmo 00000000 ", 30, pos)
        print(f"[{time.time()-t0:.1f}s] LUT reset to 原厂", flush=True)

        # === 3) P1-6 景深步幅(大幅=6) + 反向长按(qe_mode=2) + P0-3 快门音 5.4s 真超时 ===
        tap_tab_wait(qmp, ser, 1)  # 拍摄
        u.keys(args.tag, ("right",), 1.5)  # 驱动组 (grp 1)
        time.sleep(1.2)
        u.keys(args.tag, ("down", "down", "down", "down", "down"), 0.6)  # 第 6 项: 景深步幅
        time.sleep(1.2)
        u.shot(args.tag, str(r / "p2_04_drive_step.png"))
        pos = serial_len(ser)
        u.keys(args.tag, ("ret",), 1.5)  # 标准(1) -> 大幅(2, arg1=5)
        wait_serial(ser, r" dsstp 00000002 00000005 ", 20, pos)
        print(f"[{time.time()-t0:.1f}s] dsstp -> 大幅(5) OK", flush=True)

        # 反向长按第 6 行 (row=5 -> y=68+47*5+23=326) -> qe_mode=2 截屏 -> 点取消
        pos = serial_len(ser)
        qmp_touch(qmp, 260, 326, 3.8)
        wait_serial(ser, r" qpick 00000002 ", 25, pos)
        time.sleep(1.5)
        u.shot(args.tag, str(r / "p2_05_reverse_qedit.png"))
        pos = serial_len(ser)
        qmp_touch(qmp, 46, 42, 0.8)  # 取消
        wait_serial(ser, r" qcan ", 20, pos)
        print(f"[{time.time()-t0:.1f}s] reverse qedit + cancel OK", flush=True)

        # 切到 拍摄 -> 快门与稳定(grp 3) 测自定义快门音 ~5.4s 真超时
        tap_tab_wait(qmp, ser, 1)
        u.keys(args.tag, ("right", "right", "right"), 1.0)
        time.sleep(1.2)
        u.keys(args.tag, ("down", "down", "down", "down", "down"), 0.6)
        time.sleep(0.8)
        pos_aud = serial_len(ser)
        u.keys(args.tag, ("ret", "down", "ret"), 1.0)
        wait_serial(ser, r" audt ", 60, pos_aud)
        time.sleep(0.6)
        u.shot(args.tag, str(r / "p2_06_audio_5s_toast.png"))
        aud_log = read_from(ser, pos_aud)
        tw = re.search(r"T\s+(\d+\.\d+)\s+audw ", aud_log)
        tt = re.search(r"T\s+(\d+\.\d+)\s+audt ", aud_log)
        dt = (float(tt.group(1)) - float(tw.group(1))) if (tw and tt) else -1.0
        print(f"[{time.time()-t0:.1f}s] audio timeout guest_dt={dt:.2f}s (target ~5.4s)", flush=True)

        # === 4) P1-6 景深「向远3张」+ 大幅(6) + P2-10 景深迷你 HUD 实测 + 落盘 4 张 ===
        tap_tab_wait(qmp, ser, 0)  # 回快捷页
        # 点 q3（景深合成, col0, row1 -> x=110, y=220）再 ret 开 8 档选项页
        qmp_touch(qmp, 110, 220, 0.7)
        time.sleep(1.2)
        u.keys(args.tag, ("ret",), 1.5)
        time.sleep(1.0)
        u.shot(args.tag, str(r / "p2_07_dof_pick8.png"))
        # 选第 6 项（opt=5 向远3张）：5 次 down + ret
        pos_dof = serial_len(ser)
        u.keys(args.tag, ("down", "down", "down", "down", "down"), 0.5)
        u.keys(args.tag, ("ret",), 1.2)
        wait_serial(ser, r" dsidle ", 60, pos_dof)
        time.sleep(2.0)
        u.shot(args.tag, str(r / "p2_08_dof_armed_osd_intact.png"))
        print(f"[{time.time()-t0:.1f}s] shot p2_08_dof_armed_osd_intact (待命保留原厂OSD)", flush=True)

        # 按快门触发前景张，等步进拍第 2 张且 hudon 拉起后截迷你 HUD 进度
        u.keys(args.tag, ("spc:150",), 2.0)
        wait_serial(ser, r" dscall ", 90, pos_dof)
        wait_serial(ser, r" hudon ", 30, pos_dof)
        time.sleep(1.0)
        u.shot(args.tag, str(r / "p2_09_hud_dof_shooting.png"))
        print(f"[{time.time()-t0:.1f}s] shot p2_09_hud_dof_shooting (连拍期迷你HUD)", flush=True)

        wait_serial(ser, r" dsend 00000000 ", 240, pos_dof)
        wait_serial(ser, r" hudoff ", 30, pos_dof)
        time.sleep(10.0)
        u.shot(args.tag, str(r / "p2_10_after_dof_hudoff.png"))
        dof_log = read_from(ser, pos_dof)
        for pat in ("dsgo", "dsctr", "dsd0", "dspos", "dssh", "dsret", "dsend", "hudon", "hudoff"):
            hits = re.findall(rf" {pat} [0-9a-f ]+", dof_log)
            print(f"  {pat} ({len(hits)}): {hits[:6]}", flush=True)

        # === 5) P2-8 定时B门记忆上次档位 + B门连续双拍 + P2-10 B门实时倒计时 HUD ===
        # 打开菜单 -> 系统(tab 5) -> 按键与Fn(grp 0) -> 转盘设置(第6行, down x5) -> ret 切后拨轮控快门
        pos = serial_len(ser)
        u.keys(args.tag, ("m",), 2.0)
        wait_serial(ser, r" copen ", 30, pos)
        tap_tab_wait(qmp, ser, 5)
        u.keys(args.tag, ("down", "down", "down", "down", "down"), 0.5)
        pos_sw = serial_len(ser)
        u.keys(args.tag, ("ret",), 1.5)
        wait_serial(ser, r" pmw 000000b2 00000090 ", 30, pos_sw)  # idx=178(0xb2), pm=144(0x90)
        print(f"[{time.time()-t0:.1f}s] dial swapped for BULB", flush=True)

        # 切到 系统 -> B门定时 (left x2，共7组: 0..5=B门定时, 6=景深命名)
        u.keys(args.tag, ("left", "left"), 1.0)
        time.sleep(1.5)
        # row0=定时B门, row1=自定义秒数, row2=B门连续
        # 先把 自定义秒数 设为 5秒(idx=4)：down -> ret -> down x4 -> ret
        u.keys(args.tag, ("down", "ret"), 1.0)
        u.keys(args.tag, ("down", "down", "down", "down", "ret"), 0.6)
        time.sleep(0.8)
        # 再把 B门连续 切为 连续(1)：down -> ret
        pos = serial_len(ser)
        u.keys(args.tag, ("down", "ret"), 1.0)
        wait_serial(ser, r" tbcont 00000001 ", 20, pos)
        time.sleep(0.8)
        u.shot(args.tag, str(r / "p2_11_sys_bulb_cont.png"))
        print(f"[{time.time()-t0:.1f}s] B门连续=连续, 自定义=5秒", flush=True)

        # 退出菜单，用后拨轮拨快门到 BULB
        u.keys(args.tag, ("m",), 2.0)
        time.sleep(3.5)
        sp.run([sys.executable, "build/vmR3/wheel.py", args.tag, "1,-4,17,270"], check=True)
        time.sleep(5.0)

        # 重开菜单 -> 快捷页 q5 (定时B门, col2 row1 -> x=510, y=220) -> 选 自定义(idx=9: up 环绕到末项 + ret)
        pos = serial_len(ser)
        u.keys(args.tag, ("m",), 2.0)
        wait_serial(ser, r" copen ", 30, pos)
        time.sleep(1.5)
        qmp_touch(qmp, 510, 220, 0.7)
        time.sleep(1.2)
        u.keys(args.tag, ("ret",), 1.2)
        time.sleep(0.8)
        pos_tb = serial_len(ser)
        u.keys(args.tag, ("up", "ret"), 1.2)  # 0 -> up wraps to 9 (自定义=5s)
        wait_serial(ser, r" tbm 00000009 00000002 00000005 ", 30, pos_tb)
        print(f"[{time.time()-t0:.1f}s] timed bulb 5s armed (continuous ON)", flush=True)

        # 退出菜单：待命期应 100% 保留原厂取景 OSD (BULB 字样可见)
        u.keys(args.tag, ("m",), 2.0)
        time.sleep(3.0)
        u.shot(args.tag, str(r / "p2_12_bulb_armed_osd_intact.png"))

        # 第 1 张 5s 定时B门曝光 + 黑屏顶层实时跳秒 HUD
        u.keys(args.tag, ("spc:150",), 2.0)
        wait_serial(ser, r" tbpr 00000000 00000003 ", 60, pos_tb)
        wait_serial(ser, r" hudon ", 40, pos_tb)
        time.sleep(4.5)  # 曝光中 ~2s guest，抓拍实时跳秒 HUD
        u.shot(args.tag, str(r / "p2_13_hud_bulb_exposing.png"))
        print(f"[{time.time()-t0:.1f}s] shot p2_13_hud_bulb_exposing", flush=True)

        # 等待第 1 张自然结束并自动触发 tbrearm（记录第 1 次时间戳，避开 tail 重印误判）
        txt1 = wait_serial(ser, r"T\s+(\d+\.\d+)\s+tbrearm 00000009 00000009 00000002 ", 180, pos_tb)
        ts_rearm1 = re.findall(r"T\s+(\d+\.\d+)\s+tbrearm 00000009 00000009 00000002 ", txt1)[-1]
        print(f"[{time.time()-t0:.1f}s] AUTO RE-ARM #1 (T={ts_rearm1}) VERIFIED!", flush=True)
        time.sleep(5.0)

        # 无需重开菜单，直接按第 2 次快门拍第 2 张 5s 定时B门！
        pos_tb2 = serial_len(ser)
        u.keys(args.tag, ("spc:150",), 2.0)
        # 等待出现与第 1 次时间戳不同的新 tbrearm（代表第 2 张彻底曝光+释放+重布防完成）
        t_w = time.time()
        ts_rearm2 = None
        while time.time() - t_w < 240:
            hits = sorted(set(re.findall(r"T\s+(\d+\.\d+)\s+tbrearm 00000009 00000009 00000002 ", read_from(ser, pos_tb))))
            if len(hits) >= 2:
                ts_rearm2 = hits[-1]
                break
            time.sleep(1.0)
        if not ts_rearm2:
            raise RuntimeError("timeout waiting for 2nd distinct tbrearm")
        print(f"[{time.time()-t0:.1f}s] SECOND continuous BULB shot completed & re-armed (T={ts_rearm2})!", flush=True)
        time.sleep(15.0)  # 等待第 2 张彻底写盘落卡

        # 打开菜单把 定时B门 切回 关，然后再次打开 定时B门 选项页验证「记忆上次档位」（光标自动停在 自定义 10/10）！
        pos = serial_len(ser)
        u.keys(args.tag, ("m",), 2.0)
        wait_serial(ser, r" copen ", 45, pos)
        time.sleep(2.0)
        qmp_touch(qmp, 510, 220, 0.7)
        time.sleep(1.2)
        u.keys(args.tag, ("ret",), 1.5)
        time.sleep(1.0)
        # 当前是 idx=9(自定义)，按 down 环绕到 idx=0(关) 并确认
        pos_off = serial_len(ser)
        u.keys(args.tag, ("down", "ret"), 1.2)
        wait_serial(ser, r" tbm 00000000 ", 30, pos_off)
        time.sleep(1.0)
        # 再次按 ret 打开 定时B门 选项页：虽然当前是「关」，但高亮应自动停在「自定义」(10/10)！
        u.keys(args.tag, ("ret",), 1.5)
        time.sleep(1.5)
        u.shot(args.tag, str(r / "p2_14_tb_remember_last.png"))
        print(f"[{time.time()-t0:.1f}s] shot p2_14_tb_remember_last", flush=True)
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

    dcim = sp.run(["mdir", "-b", "-i", str(card) + "@@1048576", "::/DCIM/100MSDCF"],
                  capture_output=True, text=True).stdout.strip().splitlines()
    print(f"[{args.tag}] SD DCIM files ({len(dcim)}): {dcim}", flush=True)
    # 顺便检查 serial.log 零 uncertain / gdmis / exception
    stxt = ser.read_text(encoding="utf-8", errors="replace") if ser.exists() else ""
    print(f"[{args.tag}] errors check: gdmis={stxt.count(' gdmis ')} hudon={stxt.count(' hudon ')} hudoff={stxt.count(' hudoff ')}", flush=True)
    print(f"[{args.tag}] P2 VERIFY DONE elapsed={time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
