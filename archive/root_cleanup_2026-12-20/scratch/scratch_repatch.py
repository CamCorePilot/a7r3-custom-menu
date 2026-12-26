# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
old = 's.admission=1;s.r.phase=MP_RESIDENT;install_input_hook();'
assert d.count(old) == 1
new = 's.admission=1;s.r.phase=MP_RESIDENT;install_input_hook();hijack_stock_menu(1);'
d = d.replace(old, new)

# periodic re-patch while no page is live (the stock UI rewrites its 0xaa node)
anchor = 'else if(s.r.phase==MP_RESIDENT){'
assert d.count(anchor) == 1
d = d.replace(anchor, anchor + 'if(!s.r.view_live&&++s.repatch>=8){s.repatch=0;hijack_stock_menu(1);}')

a2 = 'uint32_t boot_marked;'
assert d.count(a2) == 1
d = d.replace(a2, a2 + 'uint32_t repatch;')
open(P, 'wb').write(d.encode('utf-8'))
print('periodic re-patch every 8 ticks while no page is live')
