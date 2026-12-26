from pathlib import Path

p = Path(r"C:\Deepseek document\a7r3_fw_v310\src\a7r3-native-ui\menu-ui\probe_v7.c")
s = p.read_text(encoding="utf-8")
bad = r'#ifndef PROBE_SYMBOL\n#define PROBE_SYMBOL commandA700\n#endif\n__attribute__((visibility("default"))) uint8_t PROBE_SYMBOL(struct plugin_packet *p) {'
good = '#ifndef PROBE_SYMBOL\n#define PROBE_SYMBOL commandA700\n#endif\n' + \
       '__attribute__((visibility("default"))) uint8_t PROBE_SYMBOL(struct plugin_packet *p) {'
print("found", bad in s)
s = s.replace(bad, good)
p.write_text(s, encoding="utf-8", newline="\n")
print("done")
