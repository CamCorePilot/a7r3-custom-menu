from pathlib import Path

p = Path(r"C:\Deepseek document\a7r3_fw_v310\tools\svc\svc_auto.py")
s = p.read_text(encoding="utf-8")
s = s.replace(
    'sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))',
    'sys.path.insert(0, os.path.join(ROOT, "tools", "svc"))\nimport senser_session  # noqa: E402',
)
s = s.replace(
    '    subprocess.Popen([PY, DAEMON, "--mode", "msc", "--work", WORK], cwd=ROOT,',
    '    mode = "attach" if senser_session.present_instances(senser_session.VID_SVC, senser_session.PID_SVC) else "msc"\n'
    '    subprocess.Popen([PY, DAEMON, "--mode", mode, "--work", WORK], cwd=ROOT,',
)
s = s.replace(
    'def stop_session():\n    send("quit-leave", 15)\n    time.sleep(4)',
    'def stop_session():\n    send("quit-leave", 15)\n'
    '    for _ in range(40):\n'
    '        if not senser_session.present_instances(senser_session.VID_SVC, senser_session.PID_SVC):\n'
    '            break\n'
    '        time.sleep(0.5)',
)
s = s.replace(
    '    restore_driver()\n    if os.path.exists(LOCK):',
    '    time.sleep(2)\n    restore_driver()\n    if os.path.exists(LOCK):',
)
s = s.replace(
    '        if len(argv) > 2:\n            install(argv[2])',
    '        send("term on", 15)\n        if len(argv) > 2:\n            install(argv[2])',
)
s = s.replace(
    '        if len(argv) > 3:\n            send("term on", 15)\n            print(pcmd(argv[3]))',
    '        if len(argv) > 3:\n            print(pcmd(argv[3]))',
)
p.write_text(s, encoding="utf-8")
print("patched")
