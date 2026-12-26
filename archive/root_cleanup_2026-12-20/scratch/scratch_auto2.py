P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
nl = '\n'

# --- 1) rewrite hijack_stock_menu with a dry-run mode -----------------------
old_start = d.find('static int hijack_stock_menu(void){')
old_end = d.find('\n}', old_start)
assert old_start > 0 and old_end > old_start
new_fn = '''static int hijack_stock_menu(int apply){
 struct a7_menu_snapshot q;
 if(a7_menu_take_snapshot(s.a.reader,s.a.reader_context,s.a.view_manager_global,s.a.view_registry_singleton,0xaa,&q)){s.page.report.draws=0;return 0;}
 if(q.selected_count!=1||!q.selected_node){s.page.report.draws=0;return 0;}
 if(eq(q.selected_module,MP_CORE_PATH)){s.page.report.draws=1;return 1;}
 s.page.report.draws=2;
 if(!apply)return 1;
 uint32_t*n=(uint32_t*)(uintptr_t)q.selected_node;
 n[4]=(uint32_t)(uintptr_t)MP_CORE_PATH;n[5]=(uint32_t)(uintptr_t)MP_FACTORY_NAME;
 return 1;
}'''
d = d[:old_start] + new_fn + d[old_end + 2:]

# --- 2) state for the delayed one-shot --------------------------------------
a = 'uint32_t probe_open,probe_done;struct a7_navigation_result probe_nav;'
assert d.count(a) == 1
d = d.replace(a, a + 'uint32_t auto_ticks,auto_done;')

# --- 3) resident tick: hijack once after ~40 ticks (~10 s) ------------------
r = 'else if(s.r.phase==MP_RESIDENT){if(!s.r.view_live)hijack_stock_menu();'
assert d.count(r) == 1
d = d.replace(r, 'else if(s.r.phase==MP_RESIDENT){if(!s.r.view_live&&!s.auto_done&&++s.auto_ticks>=40){s.auto_done=1;hijack_stock_menu(1);}')

# --- 4) diagnostic op=1 = read-only ownership check (no patch, no open) -----
diag = ' if(op==2&&!s.probe_done){s.probe_open=1;if(!schedule())return 2;return cached(out);}'
assert d.count(diag) == 1
d = d.replace(diag, diag + nl + ' if(op==1&&!s.probe_done){s.readonly_check=1;if(!schedule())return 2;return cached(out);}')

# --- 5) do the read-only check in the resident tick -------------------------
r2 = 'else if(s.r.phase==MP_RESIDENT){if(!s.r.view_live&&!s.auto_done&&++s.auto_ticks>=40){s.auto_done=1;hijack_stock_menu(1);}'
assert d.count(r2) == 1
d = d.replace(r2, r2 + 'if(s.readonly_check){s.readonly_check=0;hijack_stock_menu(0);}')

a2 = 'uint32_t auto_ticks,auto_done;'
assert d.count(a2) == 1
d = d.replace(a2, a2 + 'uint32_t readonly_check;')

# --- 6) probe now patches explicitly ---------------------------------------
p = 'if(s.probe_done)return 1;s.probe_done=1;\n hijack_stock_menu();'
assert d.count(p) == 1, d.count(p)
d = d.replace(p, 'if(s.probe_done)return 1;s.probe_done=1;\n hijack_stock_menu(1);')

open(P, 'wb').write(d.encode('utf-8'))
print('auto hijack (delayed, once) + read-only diagnostic op=1 wired')
