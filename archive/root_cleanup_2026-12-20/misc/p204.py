import json
syms=json.load(open(r'C:/Codex document/a7r3_fw_v310/build/libobj_syms.json'))
print(syms[:3])
for s in syms:
    a=s[0] if isinstance(s,list) else s.get('addr')
    if isinstance(a,str): a=int(a,0)
    if a is not None and 0xa20000<=a<=0xa30000: print(hex(a), s)
