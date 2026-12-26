P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
pairs = [
    ('s.r.factory_lr=((uint32_t)lr&0x0fffffffu)|(11u<<28);s.r.factory_rejected++;schedule();return 0;}',
     's.page.report.error=111;s.r.factory_rejected++;schedule();return 0;}'),
    ('s.r.factory_lr=((uint32_t)lr&0x0fffffffu)|(13u<<28);s.r.factory_rejected++;schedule();return 0;}',
     's.page.report.error=113;s.r.factory_rejected++;schedule();return 0;}'),
    ('s.r.factory_lr=((uint32_t)lr&0x0fffffffu)|(14u<<28);s.r.factory_rejected++;return 0;}',
     's.page.report.error=114;s.r.factory_rejected++;return 0;}'),
]
for old, new in pairs:
    assert d.count(old) == 1, old[:70]
    d = d.replace(old, new)
# also record gfx stage/pre validity friendly codes: publish s.gfx.report is automatic
open(P, 'wb').write(d.encode('utf-8'))
print('instrumented post-guard steps into page.report.error')
