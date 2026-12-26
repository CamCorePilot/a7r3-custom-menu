"""无探针最新正式包单次开机全链路 UI 回归（使用产品自带 /tmp/a7r_quick.bin 自定义快捷页）：
1. 注入合法 QK01 a7r_quick.bin（q0=188 优先卡槽, q1=209 定时B门, q8=21 景深合成；其余保持默认）
2. 真实菜单按键切换「优先卡槽 -> 插槽2」
3. 真实菜单按键选择「景深合成 -> 各2张」并实按快门触发 5 张双向包围 + 写卡
4. 使用 tbvm87 实测后拨轮 TPU ch=1 把 M 档快门调至 BULB
5. 真实菜单按键选择「定时B门 -> 45秒」，退出菜单按快门启动曝光，10s 后二次按下取消并写卡
6. 干净停机并导出全部落卡 DSC*.JPG 与关键截图
"""
import argparse, hashlib, os, re, shutil, signal, struct, subprocess as sp, sys, time
from pathlib import Path

sys.path.insert(0, "tools/emu")
import emu_ui as u


def read_from(ser: Path, start_pos: int = 0) -> str:
    if not ser.exists():
        return ""
    return ser.read_bytes()[start_pos:].decode("utf-8", errors="replace")


def wait_serial(ser: Path, pattern: str, limit: int = 360, start_pos: int = 0) -> str:
    t0 = time.time()
    while time.time() - t0 < limit:
        if ser.exists():
            txt = read_from(ser, start_pos)
            if re.search(pattern, txt):
                return txt
        time.sleep(1)
    raise RuntimeError(f"timeout waiting for {pattern}")


def serial_len(ser: Path) -> int:
    return ser.stat().st_size if ser.exists() else 0


def wheel(tag: str, ch: int, step: int, count: int, delay: int = 270):
    sp.run([sys.executable, "build/vmR3/wheel.py", tag, f"{ch},{step},{count},{delay}"], check=True)


def make_quick_bin(dst: Path):
    """按 src/v82/menu-ui/quick_edit.c 格式生成合法 QK01 /tmp/a7r_quick.bin。"""
    txt = Path("src/v82/menu-ui/v7_menu_data.c").read_text(encoding="utf-8")
    im = re.search(r"v7_item_id\[.*?\]\s*=\s*\{(.*?)\};", txt, re.S)
    ids = [int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]+", im.group(1))]
    # 仅将 q0 改为 188(优先卡槽)、q1 改为 209(定时B门)
    idxs = [188, 209, 113, 2, 1, 3, 45, 40, 21]
    body = b"QK01" + b"".join(struct.pack("<I", ids[i]) for i in idxs)
    h = 0x811C9DC5
    for b in body:
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    dst.write_bytes(body + struct.pack("<I", h))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--so", default="build/vmR3/check/liba7r_menu_product_v21.so")
    ap.add_argument("--lens", default="fe50f18")
    ap.add_argument("--scale", default="4")
    ap.add_argument("--base", default="288")
    args = ap.parse_args()

    h = Path.home(); e = h / "emu"; r = e / ("run-" + args.tag)
    shutil.rmtree(r, ignore_errors=True)
    shutil.rmtree(e / ("inputs-" + args.tag), ignore_errors=True)
    r.mkdir(); (r / "work").mkdir()

    so_dst = e / "probe_module" / (args.tag + ".so")
    shutil.copyfile(args.so, so_dst)
    sha = hashlib.sha256(so_dst.read_bytes()).hexdigest()
    print(f"[{args.tag}] so={args.so} sha256={sha}", flush=True)
    sp.run(["bash", "tools/emu/make_v7_inputs.sh", "inputs-" + args.tag], env=dict(os.environ, MENU=str(so_dst)), check=True)
    pr = r / "profile"
    pr.write_text(Path("tools/emu/guest_profile.sh").read_text().replace("tail -n 14", "tail -n 220"))
    sp.run(["mcopy", "-o", "-i", str(e / ("inputs-" + args.tag) / "emmc.img") + "@@188743680", str(pr), "::profile"], check=True)
    qbin = r / "a7r_quick.bin"
    make_quick_bin(qbin)
    sp.run(["mcopy", "-o", "-i", str(e / ("inputs-" + args.tag) / "emmc.img") + "@@188743680", str(qbin), "::a7r_quick.bin"], check=True)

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
        EMOUNT_LENS=args.lens,
        PCIE_CARD_READER="0",
        QEMU_EXTRA=(
            f"-drive if=none,id=a6400-sd,file={card},format=raw "
            f"-qtest unix:{r}/qt.sock,server=on,wait=off -qtest-log /dev/null "
            f"-icount shift=1,sleep=on -monitor unix:{r}/hmp.sock,server,nowait "
            f"-d unimp -D {r}/unimp.log"
        ),
    )
    for k in list(env):
        if k.startswith(("RM3_", "VM_")) or k == "QODER_2623_CLEAR":
            env.pop(k)
    env.update(
        RM3_FOCUSLOG="1", RM3_LENSLOG="1", RM3_HS="1", RM3_WIRE="1",
        SUBMICRO_LENS_POWER="1",
        VM_ENCODER="1", VM_SCALE=args.scale, VM_LIMIT="1",
        VM_SYNC_SEQ="3", VM_DIST="1", VM_DIST_BASE=args.base,
        VM_DIST_DIV="1", VM_DIST_F07="9",
    )

    logf = (r / "run.out").open("wb")
    boot = sp.Popen(["bash", str(script)], cwd=q, env=env, start_new_session=True, stdout=logf, stderr=sp.STDOUT)
    t0 = time.time()
    ser = r / "serial.log"
    try:
        wait_serial(ser, r"\[\s*(?:2[1-9]|[3-9]\d)\.", 300)
        print(f"[{time.time()-t0:.1f}s] booted", flush=True)

        # 1) 一口气完成：开菜单 -> q0 优先卡槽切插槽2 -> q8 景深合成 -> 各2张（约 4s guest，稳妥避开菜单自动关闭）
        pos_dof = serial_len(ser)
        u.keys(args.tag, ("m", "ret", "up", "left", "ret", "down", "ret"), 2.2)
        wait_serial(ser, r" dsidle ", 120, pos_dof)
        print(f"[{time.time()-t0:.1f}s] QK01+slot2+dof armed (dsidle seen)", flush=True)
        time.sleep(3)
        u.shot(args.tag, str(r / "after_dof_arm.png"))
        u.keys(args.tag, ("spc:150",), 3.0)
        print(f"[{time.time()-t0:.1f}s] dof shutter pressed", flush=True)
        wait_serial(ser, r" dsend ", 240, pos_dof)
        print(f"[{time.time()-t0:.1f}s] dof dsend seen; waiting 45s card flush", flush=True)
        time.sleep(45)

        # 2) 同一会话：实测后拨轮 ch=1 调 M 档快门至 BULB
        wheel(args.tag, 1, -4, 17, 270)
        time.sleep(6)
        u.shot(args.tag, str(r / "after_bulb_dial.png"))
        pos_tb = serial_len(ser)
        # 重开菜单后 v7_selected 保持 8(q8)；down -> q2, left -> q1(定时B门) -> ret -> down(45秒) -> ret -> m 退出
        u.keys(args.tag, ("m", "down", "left", "ret", "down", "ret"), 2.2)
        wait_serial(ser, r" tbm 00000001 00000002 ", 120, pos_tb)
        print(f"[{time.time()-t0:.1f}s] timed bulb 45s armed", flush=True)
        u.keys(args.tag, ("m",), 2.5)
        time.sleep(4)
        u.shot(args.tag, str(r / "after_tb_arm.png"))
        u.keys(args.tag, ("spc:150",), 3.0)
        wait_serial(ser, r" tbpr 00000000 00000003 ", 90, pos_tb)
        print(f"[{time.time()-t0:.1f}s] timed bulb exposing; sleeping 10s then cancel", flush=True)
        time.sleep(10)
        u.keys(args.tag, ("spc:150",), 3.0)
        wait_serial(ser, r" tbrr ", 180, pos_tb)
        print(f"[{time.time()-t0:.1f}s] timed bulb release seen; waiting 50s card flush", flush=True)
        time.sleep(50)
    finally:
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
        for sock in ("hmp.sock", "qt.sock"):
            (r / sock).unlink(missing_ok=True)
        logf.close()
    sp.run(["mcopy", "-o", "-i", str(card) + "@@1048576", "::/DCIM/100MSDCF/DSC*", str(r)], check=False)
    print(f"[{args.tag}] STOPPED elapsed={time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
