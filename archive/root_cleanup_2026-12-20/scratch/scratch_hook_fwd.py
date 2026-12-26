# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
anchor = 'static int schedule(void);'
assert d.count(anchor) == 1
if 'static void uninstall_input_hook(void);' not in d:
    d = d.replace(anchor, 'static void uninstall_input_hook(void);\nstatic int install_input_hook(void);\n' + anchor)
    open(P, 'wb').write(d.encode('utf-8'))
    print('forward declarations added')
else:
    print('already present')
