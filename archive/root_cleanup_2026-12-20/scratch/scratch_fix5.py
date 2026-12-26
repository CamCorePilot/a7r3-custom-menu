from pathlib import Path

# 1) probe: keep diag reply bytes and add op10 (read ELF magic at libObj base)
p = Path(r"C:\Deepseek document\a7r3_fw_v310\src\a7r3-native-ui\menu-ui\probe_v7.c")
s = p.read_text(encoding="utf-8")
old_tail = """    g_reply[0] = status;
    g_reply[1] = (uint8_t)g_sel;
    g_reply[2] = (uint8_t)(g_ctx.label_live > 0xff ? 0xff : g_ctx.label_live);
    g_reply[3] = op;
    put_base(g_reply + 4, g_base);
    put_base(g_reply + 8, (uint32_t)(uintptr_t)g_ctx.layer);"""
new_tail = """    g_reply[3] = op;
    if (op != 9 && op != 10) {
        g_reply[0] = status;
        g_reply[1] = (uint8_t)g_sel;
        g_reply[2] = (uint8_t)(g_ctx.label_live > 0xff ? 0xff : g_ctx.label_live);
        put_base(g_reply + 4, g_base);
        put_base(g_reply + 8, (uint32_t)(uintptr_t)g_ctx.layer);
    }"""
assert old_tail in s
s = s.replace(old_tail, new_tail)

old_diag = """    case 9: {                                      /* diag: base + widget read */
        uint32_t w = 0; int ok;
        if (!g_base) find_libobj(&g_base);
        ok = read_mem(0, g_base + 0x129f470u, &w, 4);
        g_reply[0] = 0x20; g_reply[1] = (uint8_t)ok;
        put_base(g_reply + 4, w);
        status = 0; break; }"""
new_diag = """    case 9: {                                      /* diag: widget global read */
        uint32_t w = 0; int ok;
        if (!g_base) find_libobj(&g_base);
        ok = read_mem(0, g_base + 0x129f470u, &w, 4);
        g_reply[0] = 0x20; g_reply[1] = (uint8_t)ok;
        put_base(g_reply + 2, w);
        status = 0; break; }
    case 10: {                                     /* diag: ELF magic at libObj base */
        uint32_t m = 0; int ok;
        if (!g_base) find_libobj(&g_base);
        ok = read_mem(0, g_base, &m, 4);
        g_reply[0] = 0x30; g_reply[1] = (uint8_t)ok;
        put_base(g_reply + 2, m);
        status = 0; break; }"""
assert old_diag in s
s = s.replace(old_diag, new_diag)
p.write_text(s, encoding="utf-8")

# 2) svc_auto: remount /usr rw + tmpfs before install
q = Path(r"C:\Deepseek document\a7r3_fw_v310\tools\svc\svc_auto.py")
t = q.read_text(encoding="utf-8")
old_inst = '''    print(send("sh! mount -t tmpfs -o size=4m,mode=0755 tmpfs /tmp_bt", 25))'''
new_inst = '''    print(send("sh! mount -o remount,rw /usr", 25))
    print(send("sh! mount -t tmpfs -o size=4m,mode=0755 tmpfs /tmp_bt", 25))'''
assert old_inst in t
t = t.replace(old_inst, new_inst)
q.write_text(t, encoding="utf-8")
print("patched probe + svc_auto")
