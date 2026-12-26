"""Experimental hook: point the stock MENU registry node (id 0xaa) at our module/factory,
and let diagnostic op=2 push the same open event the MENU key uses."""
import sys

P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
nl = '\r\n' if '\r\n' in d else '\n'
print('line ending', repr(nl))

# 1) extra state
anchor_state = 'void*reference,*queued,*current;uint32_t initialized,admission,vm,aa,aa_vptr,inside_timer,stop_requested,close_submitted,remove_ticks,drained,host_busy;'
assert d.count(anchor_state) == 1
d = d.replace(anchor_state, anchor_state + 'uint32_t probe_open,probe_done;struct a7_navigation_result probe_nav;')

# 2) helper right before the timer callback body: insert before 'static void* factory_inner'
anchor = 'static void*factory_inner('
assert d.count(anchor) == 1
helper = (
    'static int hijack_stock_menu(void){' + nl +
    ' /* Point the stock MENU registry node (view 0xaa) at this module so the' + nl +
    '  * original open path resolves our factory instead of viewUnified2. Only the' + nl +
    '  * two name pointers of an already validated node are replaced. */' + nl +
    ' struct a7_menu_snapshot q;' + nl +
    ' if(a7_menu_take_snapshot(s.a.reader,s.a.reader_context,s.a.view_manager_global,s.a.view_registry_singleton,0xaa,&q))return 0;' + nl +
    ' if(q.selected_count!=1||!q.selected_node)return 0;' + nl +
    ' if(eq(q.selected_module,MP_CORE_PATH))return 1;' + nl +
    ' uint32_t*n=(uint32_t*)(uintptr_t)q.selected_node;' + nl +
    ' n[4]=(uint32_t)(uintptr_t)MP_CORE_PATH;n[5]=(uint32_t)(uintptr_t)MP_FACTORY_NAME;' + nl +
    ' return 1;' + nl +
    '}' + nl +
    'static int probe_stock_open(void){' + nl +
    ' if(s.probe_done)return 1;s.probe_done=1;hijack_stock_menu();' + nl +
    ' a7_navigation_target(&s.a.navigation,0,0xaa,19,&s.probe_nav);' + nl +
    ' s.r.stock.attempted=1;s.r.stock.returned=s.probe_nav.status;s.r.stock.exception=s.probe_nav.caught_exception;' + nl +
    ' return s.probe_nav.submitted;' + nl +
    '}' + nl)
d = d.replace(anchor, helper + anchor)

# 3) run it in the resident timer branch
anchor_res = ' else if(s.r.phase==MP_RESIDENT){' + nl
assert d.count(anchor_res) == 1
d = d.replace(anchor_res, anchor_res + '  if(s.probe_open&&!s.probe_done)probe_stock_open();' + nl)

# 4) diagnostic op=2 arms the probe instead of the old machinery when nothing ran yet
anchor_diag = 'static int diagnostic_request(uint32_t op,struct mp_report*out){if(lp_closed(&s.power)||!out||query(out)||out->phase!=MP_RESIDENT||(op!=1&&op!=2))return 3;'
assert d.count(anchor_diag) == 1
d = d.replace(anchor_diag, anchor_diag + nl +
              ' if(op==2&&!s.probe_done){s.probe_open=1;if(!schedule())return 2;return cached(out);}')

open(P, 'wb').write(d.encode('utf-8'))
print('patched product.c')
