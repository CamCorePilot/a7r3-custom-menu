import importlib.util, sys, struct
spec = importlib.util.spec_from_file_location('d', r'tools\init_disasm.py')
m = importlib.util.module_from_spec(spec); sys.modules['d'] = m; spec.loader.exec_module(m)
b = m.b
objs = []
for x in m.syms('.symtab'):
    if x['val'] and (x['info'] & 0xf) in (1,):
        objs.append(x)
def at(addr, n=16):
    for s in m.secs:
        if s['addr'] and s['addr'] <= addr < s['addr'] + s['size']:
            o = s['off'] + (addr - s['addr'])
            return b[o:o + n]
    return None
for x in sorted(objs, key=lambda z: z['val']):
    d = at(x['val'], min(x['size'] or 0, 64))
    words = ''
    if d:
        words = ' '.join(f'{w:#010x}' for w in struct.unpack_from(f'<{len(d)//4}I', d.ljust((len(d)//4)*4, b'\0')))
    print(f"{x['val']:#08x} {x['size']:4d} {x['name']:28s} {words}")
