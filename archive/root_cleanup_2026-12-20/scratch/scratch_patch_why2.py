P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
start = 'if(!s.admission||__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)||s.r.phase!=MP_RESIDENT'
end = '!mpr_factory_context(&s.route,s.aa))'
i = d.find(start)
j = d.find(end, i)
assert i > 0 and j > i, (i, j)
guard = d[i:j + len(end)]
print('guard length', len(guard))
replacement = ('{uint32_t why=1;'
               'if(!s.admission||s.r.phase!=MP_RESIDENT||s.r.view_live||s.gfx.report.uncertain||'
               '__atomic_load_n(&s.stop_requested,__ATOMIC_ACQUIRE)){why=1;}'
               'else if(id!=0xffc&&id!=0xaa){why=2;}'
               'else if((uintptr_t)manager!=s.vm){why=3;}'
               'else if(!s.a.refresh()){why=4;}'
               'else if(!take()){why=5;}'
               'else if(!registry_ours()){why=6;}'
               'else if(count(0xffc)){why=7;}'
               'else if(!aa_current()){why=8;}'
               'else if(!row_clear()){why=9;}'
               'else if(!mpr_factory_context(&s.route,s.aa)){why=10;}'
               'else{why=0;}'
               'if(why){s.r.diagnostic.stage=why;s.r.factory_rejected++;schedule();return 0;}}')
d = d[:i] + replacement + d[j + len(end):]
open(P, 'wb').write(d.encode('utf-8'))
print('patched')
