# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
old = '''int mp_view_content_open(void){
 if(s.v7.status)return 1;
 if(!s.boot_marked){s.boot_marked=1;bootmark();}
 uint32_t w=s.gfx.before.widget;
 if(!w)return 0;
 return v7s_create_caught(&s.v7,&s.a.graphics,w);
}'''
assert d.count(old) == 1
new = '''int mp_view_content_open(void){
 if(s.v7.status)return 1;
 if(!s.boot_marked){s.boot_marked=1;bootmark();}
 uint32_t w=s.gfx.before.widget;
 if(!w)return 0;
 int rc=v7s_create_caught(&s.v7,&s.a.graphics,w);
 /* diagnostics into the (now unused) gfx report, wiped by the next prepare */
 s.gfx.report.version=rc;
 s.gfx.report.stage=s.v7.label_live;
 s.gfx.report.status=s.v7.fonts[0];
 s.gfx.report.exception=s.v7.fonts[1];
 s.gfx.report.uncertain=0;
 s.gfx.report.create_tid=w;
 s.gfx.report.pre_valid=s.v7.status;
 s.gfx.report.post_valid=s.v7.layer?(uint32_t)(uintptr_t)s.v7.layer:0;
 s.gfx.report.label=s.v7.labels[0]?(uint32_t)(uintptr_t)s.v7.labels[0]:0;
 s.gfx.report.screen=s.v7.labels[36]?(uint32_t)(uintptr_t)s.v7.labels[36]:0;
 return rc;
}'''
d = d.replace(old, new)
open(P, 'wb').write(d.encode('utf-8'))
print('v7 create diagnostics published in the gfx report')
