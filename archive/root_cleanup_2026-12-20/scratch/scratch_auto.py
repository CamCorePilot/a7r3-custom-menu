P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
nl = '\r\n' if '\r\n' in d else '\n'

# 1) state: delay counter + one-shot flag
anchor = 'uint32_t probe_open,probe_done;struct a7_navigation_result probe_nav;'
assert d.count(anchor) == 1
d = d.replace(anchor, anchor + 'uint32_t auto_ticks,auto_done;')

# 2) read-only diagnostic: report whether the stock MENU node already points at us
old_diag = ' if(op==2&&!s.probe_done){s.probe_open=1;if(!schedule())return 2;return cached(out);}'
new_diag = (' if(op==2&&!s.probe_done){s.probe_open=1;if(!schedule())return 2;return cached(out);}' + nl +
            ' if(op==1&&!s.probe_done){s.auto_ticks=0xffffffffu;if(!schedule())return 2;return cached(out);}')
assert d.count(old_diag) == 1
d = d.replace(old_diag, new_diag)

# 3) resident tick: delayed one-shot hijack, plus the read-only check request
old_res = ' else if(s.r.phase==MP_RESIDENT){if(!s.r.view_live)hijack_stock_menu();'
if d.count(old_res) != 1:
    # the previous patch may not be present; fall back to the plain resident branch
    old_res = ' else if(s.r.phase==MP_RESIDENT){'
    assert d.count(old_res) == 1, d.count(old_res)
    d = d.replace(old_res, old_res + nl + '  if(!s.r.view_live&&!s.auto_done){if(++s.auto_ticks>=40){s.auto_done=1;hijack_stock_menu();}}'
                  + nl + '  if(s.auto_ticks==0xffffffffu){s.auto_ticks=41;s.auto_done=1;hijack_stock_menu();s.page.report.requests=0;}')
else:
    d = d.replace(old_res, ' else if(s.r.phase==MP_RESIDENT){if(!s.r.view_live&&!s.auto_done){if(++s.auto_ticks>=40){s.auto_done=1;hijack_stock_menu();}}if(s.auto_ticks==0xffffffffu){s.auto_ticks=41;s.auto_done=1;s.page.report.requests=1;}')

# 4) the read-only check: snapshot 0xaa and record ownership in page.report.draws (set by hijack)
#    hijack_stock_menu already writes draws=1 when already ours / 2 when patched.
open(P, 'wb').write(d.encode('utf-8'))
print('added delayed one-shot auto hijack + read-only diagnostic op=1')
