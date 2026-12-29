"""免重复 driver bind 直连相机，核验 /usr 只读挂载与 .so 哈希，并拉取 /tmp/a7r_trace.txt。

  .venv/Scripts/python.exe tools/svc_direct.py [输出文件名]

deploy_so.py 用这里的 connect() 和 release()。
"""
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools" / "svc"))


def open_direct_session():
    """免重复 driver bind 直连相机；遇僵死会话或切换卡顿自动探活与软件 USB 重插自愈。"""
    import senser_session
    import svc_auto

    svc_auto.kill_stale_daemons()
    if senser_session.present_instances(senser_session.VID_SVC, senser_session.PID_SVC):
        try:
            s = senser_session.Senser.attach()
            s.hasp()   # 探活验证端点真正可通信
            return s
        except Exception as e:  # noqa: BLE001
            print("  stale PID 0336 session (%s); software USB replug..." % (e,), flush=True)
            senser_session.usb_cycle(senser_session.VID_SVC, senser_session.PID_SVC)
            time.sleep(3)

    return senser_session.Senser.from_msc()


def connect(wait=300):
    """Wait for the camera on USB and return a session with the terminal open."""
    import senser_session as ss
    end, error = time.time() + wait, "电脑上没有看到相机"
    while time.time() < end:
        if ss.present_instances(ss.VID_MSC, ss.PID_MSC) or ss.present_instances(ss.VID_SVC, ss.PID_SVC):
            session = None
            try:
                session = open_direct_session()
                session.term_on()
                time.sleep(0.5)
                return session
            except Exception as e:  # noqa: BLE001
                if session:
                    session.close()
                error = e
                print("  没连上，再试一次：%s" % e, flush=True)
                time.sleep(5)
        else:
            time.sleep(1)
    raise RuntimeError("连不上相机（%s）。把相机关机再开机，胶片选“原厂”，重新插线再试" % error)


def release():
    """Give the camera back to Windows: with our driver it does not show up as a disk."""
    import senser_session as ss
    if not any(service == "WINUSB" for _, service in ss.instances(ss.VID_MSC, ss.PID_MSC)):
        return
    try:
        ss.unbind()
    except Exception as e:  # noqa: BLE001
        print("  没能恢复 Windows 自带的 USB 驱动，电脑可能看不到相机的存储卡。可运行 "
              "tools\\pmca-reloaded\\pmca-console.exe driver unbind -y（%s）" % e, flush=True)


def main():
    out_name = sys.argv[1] if len(sys.argv) > 1 else time.strftime("trace_%Y%m%d_%H%M%S.txt")
    out_path = ROOT / "dumps" / "s1" / out_name
    if out_path.exists():
        out_path = out_path.with_name("%s_%d%s" % (out_path.stem, int(time.time()), out_path.suffix))

    session = open_direct_session()
    try:
        session.term_on()
        time.sleep(0.5)
        print("MOUNT:", session.run('mount | busybox grep " /usr "', timeout=15.0, force=True).strip(), flush=True)
        print("SHA1:", session.run("busybox sha1sum /usr/lib/liba7r_menu_product_v21.so", timeout=15.0, force=True).strip(), flush=True)
        print("GOOD:", session.run("busybox sha1sum /usr/lib/liba7r_menu_product_v21.so.good", timeout=15.0, force=True).strip(), flush=True)
        n = session.pull("/tmp/a7r_trace.txt", str(out_path))
        print("PULLED:", out_path, n, "bytes", flush=True)
    finally:
        try:
            session.term_off()
            session.close(leave_service_mode=True)
        except BaseException:  # noqa: BLE001
            pass


if __name__ == "__main__":
    main()
