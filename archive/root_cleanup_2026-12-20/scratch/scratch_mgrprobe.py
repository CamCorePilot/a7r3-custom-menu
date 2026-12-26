# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
old = ' if(op==1&&!s.probe_done){s.readonly_check=1;if(!schedule())return 2;return cached(out);}'
assert d.count(old) == 1, d.count(old)
new = (' if(op==1&&!s.probe_done){'
       'uint32_t em=(uint32_t)(uintptr_t)s.a.navigation.event_manager;'
       's.stock.attempted=em;'
       'uint32_t v0=0,v20=0,v24=0,v4=0;'
       's.a.reader(s.a.reader_context,em,&v0,4);'
       's.a.reader(s.a.reader_context,em+4,&v4,4);'
       's.a.reader(s.a.reader_context,em+0x20,&v20,4);'
       's.a.reader(s.a.reader_context,em+0x24,&v24,4);'
       's.stock.returned=v0;s.stock.exception=v20;'
       's.page.report.exits=v4;s.page.report.ticks=v24;'
       's.page.report.draws=0;'
       'if(!schedule())return 2;return cached(out);}')
d = d.replace(old, new)
open(P, 'wb').write(d.encode('utf-8'))
print('op=1 now reports the event-manager shape')
