# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\v7_screen.c'
lines = open(P, 'rb').read().decode('utf-8').split('\n')
out = []
patched = False
for i, ln in enumerate(lines):
    s = ln.strip()
    if not patched and s == 'c->api.layer_active(c->layer, 1);':
        # ensure this is the create-tail one (previous line sets the footer text)
        prev = lines[i - 1].strip() if i else ''
        if 'L_FOOTER, k_footer' in prev:
            out.append('    /* Fill every label before the layer first paints; the stock layer')
            out.append('     * renders at creation time, so later label_text alone may never reach')
            out.append('     * the first frame. */')
            out.append('    c->status = 1;')
            out.append('    if (!v7s_quick(c, 0)) { c->status = 46; return 0; }')
            out.append('    c->api.layer_active(c->layer, 1);')
            nxt = lines[i + 1].strip() if i + 1 < len(lines) else ''
            if nxt == 'c->status = 1;':
                lines[i + 1] = '\0drop'  # remove the duplicate
            patched = True
            continue
    if ln == '\0drop':
        continue
    out.append(ln)
assert patched, 'create tail not found'
open(P, 'wb').write('\n'.join(out).encode('utf-8'))
print('v7s_create: first frame filled before activation')
