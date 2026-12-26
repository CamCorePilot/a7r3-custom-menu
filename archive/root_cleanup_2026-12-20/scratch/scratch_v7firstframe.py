# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\v7_screen.c'
d = open(P, 'rb').read().decode('utf-8')
old = '''    if (!make_label(c, L_FOOTER, &layer_id, 8, FOOTER_Y, 624, 24)) { c->status = 45; return 0; }
    if (!put_text(c, L_FOOTER, k_footer)) { c->status = 45; return 0; }
    c->api.layer_active(c->layer, 1);
    c->status = 1;
    return 1;
}'''
assert d.count(old) == 1, d.count(old)
new = '''    if (!make_label(c, L_FOOTER, &layer_id, 8, FOOTER_Y, 624, 24)) { c->status = 45; return 0; }
    if (!put_text(c, L_FOOTER, k_footer)) { c->status = 45; return 0; }
    /* Fill every label before the layer's first paint, then activate it: the
     * stock layer renders at creation time, so later label_text alone is not
     * guaranteed to reach the first frame. */
    c->status = 1;
    if (!v7s_quick(c, 0)) { c->status = 46; return 0; }
    c->api.layer_active(c->layer, 1);
    return 1;
}'''
d = d.replace(old, new)
open(P, 'wb').write(d.encode('utf-8'))
print('v7s_create now fills the first frame before activating the layer')
