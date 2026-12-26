P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')

pairs = [
    ('if(!a7_gfx_prepare(&s.gfx,&s.a.graphics,s.r.owner)||!schedule()){s.r.factory_rejected++;schedule();return 0;}',
     'if(!a7_gfx_prepare(&s.gfx,&s.a.graphics,s.r.owner)||!schedule()){'
     's.r.factory_lr=((uint32_t)lr&0x0fffffffu)|(11u<<28);s.r.factory_rejected++;schedule();return 0;}'),
    ('struct a7_lean_view*v=s.a.record_allocate(1,sizeof(*v));if(!v){s.r.factory_rejected++;schedule();return 0;}',
     'struct a7_lean_view*v=s.a.record_allocate(1,sizeof(*v));if(!v){'
     's.r.factory_lr=((uint32_t)lr&0x0fffffffu)|(13u<<28);s.r.factory_rejected++;schedule();return 0;}'),
    ('if(!a7_lean_construct(v,&s.view_api,&s.view,manager)){s.a.record_release(v);s.r.factory_rejected++;return 0;}',
     'if(!a7_lean_construct(v,&s.view_api,&s.view,manager)){s.a.record_release(v);'
     's.r.factory_lr=((uint32_t)lr&0x0fffffffu)|(14u<<28);s.r.factory_rejected++;return 0;}'),
]
for old, new in pairs:
    assert d.count(old) == 1, old[:60]
    d = d.replace(old, new)
open(P, 'wb').write(d.encode('utf-8'))
print('patched post-guard reason codes')
