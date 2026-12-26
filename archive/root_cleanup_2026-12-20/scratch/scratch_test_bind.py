import subprocess
import sys

inner = '"C:\\Deepseek document\\a7r3_fw_v310\\tools\\pmca-reloaded\\pmca-console.exe" driver bind --yes --lang en-US --id USB\\VID_054C&PID_0BFF > "C:\\Deepseek document\\a7r3_fw_v310\\dumps\\s2\\bind_out.txt" 2>&1'
q = lambda s: "'" + s.replace("'", "''") + "'"
ps = ("$p = Start-Process -FilePath cmd.exe -ArgumentList '/c', %s -Wait -PassThru -WindowStyle Hidden -Verb RunAs; "
      "exit $p.ExitCode") % q('"' + inner + '"')
print(ps)
r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
                   capture_output=True, text=True, timeout=180)
print("rc", r.returncode)
print("stdout", r.stdout[:2000])
print("stderr", r.stderr[:2000])
