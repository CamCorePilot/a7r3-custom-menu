# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\v7_screen.h'
d = open(P, 'rb').read().decode('utf-8')
if 'extern "C" {\n#endif\n\n#define V7S_MAX_LABELS' not in d:
    d = d.replace('#include "v7_menu_data.h"\n',
                  '#include "v7_menu_data.h"\n\n#ifdef __cplusplus\nextern "C" {\n#endif\n', 1)
    # close before the last #endif
    idx = d.rfind('#endif')
    d = d[:idx] + '#ifdef __cplusplus\n}\n#endif\n' + d[idx:]
    open(P, 'wb').write(d.encode('utf-8'))
    print('v7_screen.h: whole API wrapped in extern C')
else:
    print('already wrapped')
