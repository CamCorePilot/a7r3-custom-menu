from pathlib import Path

p = Path(r"C:\Deepseek document\a7r3_fw_v310\src\a7r3-native-ui\scripts\build_ui_artifacts.py")
s = p.read_text(encoding="utf-8")
s = s.replace("libproA7.so.map", "libproFA.so.map")
s = s.replace("libproA7.so", "libproFA.so")
s = s.replace('"commandA700"', '"commandFA00"')
s = s.replace("f\"-Wl,--version-script,{ui_dir / 'libproFA.so.map'}\",",
              "f\"-Wl,--version-script,{ui_dir / 'libproFA.so.map'}\",\n                    \"-DPROBE_SYMBOL=commandFA00\",")
p.write_text(s, encoding="utf-8")
print("ok")
