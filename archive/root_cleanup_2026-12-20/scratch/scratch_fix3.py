from pathlib import Path

p = Path(r"C:\Deepseek document\a7r3_fw_v310\tools\svc\svc_auto.py")
s = p.read_text(encoding="utf-8")

old_install = '''def install(local):
    remote = "/tmp_bt/fa.so"
    print(send('push "%s" %s' % (local.replace("\\\\", "/"), remote), 60))
    print(send("sh! cat %s > /usr/lib/libproFA.so" % remote, 40))
    print(send("sh! chmod 0555 /usr/lib/libproFA.so", 40))
    print(send("sh! sync", 40))'''
new_install = '''def install(local):
    local = os.path.abspath(local)
    remote = "/tmp_bt/fa.so"
    print(send('push "%s" %s' % (local.replace("\\\\", "/"), remote), 60))
    print(send("sh! cp %s /usr/lib/libproFA.so; chmod 0555 /usr/lib/libproFA.so; sync" % remote, 40))'''
assert old_install in s, "install block not found"
s = s.replace(old_install, new_install)

old_wait = '''    line = wait_for(r"^\\[[^\\]]+\\] (?:OK|ERR|FATAL) *%s\\b.*$" % re.escape(verb), before, timeout)
    return line or "(no reply)"'''
new_wait = '''    line = wait_for(r"^\\[[^\\]]+\\] (?:OK|ERR|FATAL) *%s\\b.*$" % re.escape(verb), before, timeout)
    if line and "FATAL" in line:
        raise SystemExit("daemon died: " + line)
    return line or "(no reply)"'''
assert old_wait in s, "wait block not found"
s = s.replace(old_wait, new_wait)

p.write_text(s, encoding="utf-8")
print("patched")
