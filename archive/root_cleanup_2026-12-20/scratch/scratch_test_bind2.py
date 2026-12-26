import sys
sys.path.insert(0, r'tools\svc')
import senser_session as s

rc, text = s._console_elevated(["driver", "bind", "--yes", "--lang", "en-US",
                                "--id", r"USB\VID_054C&PID_0BFF"], 180)
print("bind rc", rc)
print(text)
print("device_path", s.device_path(s.VID_MSC, s.PID_MSC))
print("service instances", s.instances(s.VID_MSC, s.PID_MSC))
