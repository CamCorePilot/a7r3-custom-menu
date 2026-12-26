import importlib.util, sys
spec = importlib.util.spec_from_file_location('d', r'tools\init_disasm.py')
m = importlib.util.module_from_spec(spec)
sys.modules['d'] = m
spec.loader.exec_module(m)
print([(s['nm'], s['typ'], hex(s['addr']), s['size'], s['link']) for s in m.secs])
print('nsyms', len(m.allsyms))
print(sorted((hex(k), v) for k, v in m.allsyms.items())[:60])
print('main addrs', [(hex(k), v) for k, v in m.allsyms.items() if v == 'main'])
for sn in ('.symtab', '.dynsym'):
    for x in m.syms(sn)[:5]:
        print(sn, x)
