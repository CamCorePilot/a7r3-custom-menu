P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')

# 1) counters inside hijack_stock_menu
old = ''' if(a7_menu_take_snapshot(s.a.reader,s.a.reader_context,s.a.view_manager_global,s.a.view_registry_singleton,0xaa,&q)){s.page.report.draws=0;return 0;}'''
new = ''' if(a7_menu_take_snapshot(s.a.reader,s.a.reader_context,s.a.view_manager_global,s.a.view_registry_singleton,0xaa,&q)){s.page.report.draws=0;s.page.report.event_count++;return 0;}'''
assert d.count(old) == 1, 'snapshot anchor'
d = d.replace(old, new)

old2 = ''' if(!apply)return 1;
 uint32_t*n=(uint32_t*)(uintptr_t)q.selected_node;
 n[4]=(uint32_t)(uintptr_t)MP_CORE_PATH;n[5]=(uint32_t)(uintptr_t)MP_FACTORY_NAME;
 return 1;'''
new2 = ''' if(!apply)return 1;
 uint32_t*n=(uint32_t*)(uintptr_t)q.selected_node;
 n[4]=(uint32_t)(uintptr_t)MP_CORE_PATH;n[5]=(uint32_t)(uintptr_t)MP_FACTORY_NAME;
 s.page.report.requests++;
 return 1;'''
assert d.count(old2) == 1, 'patch anchor'
d = d.replace(old2, new2)

# 2) resident tick: re-check every 10 ticks while no page is live
old3 = 'if(!s.r.view_live&&!s.auto_done&&++s.auto_ticks>=40){s.auto_done=1;hijack_stock_menu(1);}'
if d.count(old3) != 1:
    old3 = 'if(!s.r.view_live&&++s.auto_ticks>=40){s.auto_ticks=0;hijack_stock_menu(1);}'
assert d.count(old3) == 1, 'resident anchor'
d = d.replace(old3, 'if(!s.r.view_live&&++s.auto_ticks>=10){s.auto_ticks=0;hijack_stock_menu(1);}')

open(P, 'wb').write(d.encode('utf-8'))
print('continuous re-hijack every 10 ticks with counters')
