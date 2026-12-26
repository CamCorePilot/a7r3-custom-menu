import importlib.util, sys
spec = importlib.util.spec_from_file_location('d', r'tools\init_disasm.py')
m = importlib.util.module_from_spec(spec)
sys.modules['d'] = m
spec.loader.exec_module(m)
t = m.byoff['.text']
print('text addr', hex(t['addr']), 'off', hex(t['off']), 'size', t['size'])
print('ninssns', len(m.insns))
print('first', [(hex(i.address), i.mnemonic, i.op_str) for i in m.insns[:6]])
print('last', hex(m.insns[-1].address) if m.insns else None)
print('has 0x9705', 0x9705 in m.addr2i)
