import importlib.util, sys, struct
spec = importlib.util.spec_from_file_location('d', r'tools\init_disasm.py')
m = importlib.util.module_from_spec(spec); sys.modules['d'] = m; spec.loader.exec_module(m)
b = m.b
def cstr(addr):
    if not addr:
        return 'NULL'
    s = m.rdstr(addr)
    return repr(s) if s is not None else f'{addr:#x}'
base = 0x13308
print('--- mnts raw walk (5 words/entry) ---')
for i in range(22):
    off = base + i * 20
    for s in m.secs:
        if s['addr'] and s['addr'] <= off < s['addr'] + s['size']:
            o = s['off'] + (off - s['addr'])
            w = struct.unpack_from('<5I', b, o)
            print(f'[{i:02d}] {off:#x} ' + ' | '.join(cstr(x) for x in w))
            break
print('--- .rodata strings 0xa5f0..0xa8d0 ---')
import re
st = m.byoff['.rodata']
ro = b[st['off']:st['off']+st['size']]
for mm in re.finditer(rb'[\x20-\x7e]{3,}', ro):
    print(f'{st["addr"]+mm.start():#08x} {mm.group().decode()}')
