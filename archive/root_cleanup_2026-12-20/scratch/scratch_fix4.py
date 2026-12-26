from pathlib import Path

p = Path(r"C:\Deepseek document\a7r3_fw_v310\tools\svc\svc_auto.py")
s = p.read_text(encoding="utf-8")
old = '''def install(local):
    local = os.path.abspath(local)
    remote = "/tmp_bt/fa.so"
    print(send('push "%s" %s' % (local.replace("\\\\", "/"), remote), 60))'''
new = '''def install(local):
    local = os.path.abspath(local)
    remote = "/tmp_bt/fa.so"
    print(send("sh! mount -t tmpfs -o size=4m,mode=0755 tmpfs /tmp_bt", 25))
    print(send('push "%s" %s' % (local.replace("\\\\", "/"), remote), 60))'''
assert old in s, "install head not found"
s = s.replace(old, new)
p.write_text(s, encoding="utf-8")
print("patched")
