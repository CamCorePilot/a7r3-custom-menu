P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
old = ('else if(!aa_current()){why=8;}'
       'else if(!row_clear()){why=9;}'
       'else if(!mpr_factory_context(&s.route,s.aa)){why=10;}')
new = ('else if(id==0xffc&&!aa_current()){why=8;}'
       'else if(id==0xffc&&!row_clear()){why=9;}'
       'else if(id==0xffc&&!mpr_factory_context(&s.route,s.aa)){why=10;}')
assert d.count(old) == 1
d = d.replace(old, new)
# publish() does not touch factory_lr: pack the rejection reason into its top nibble
old2 = 'if(why){s.diagnostic.report.stage=why;s.r.factory_rejected++;schedule();return 0;}'
new2 = 'if(why){s.r.factory_lr=((uint32_t)lr&0x0fffffffu)|(why<<28);s.r.factory_rejected++;schedule();return 0;}'
assert d.count(old2) == 1
d = d.replace(old2, new2)
open(P, 'wb').write(d.encode('utf-8'))
print('patched: relax AA checks for 0xaa, reason in factory_lr')
