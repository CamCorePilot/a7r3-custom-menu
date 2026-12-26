# -*- coding: utf-8 -*-
P = r'src\a7r3-native-ui\menu-ui\lean_view.c'
d = open(P, 'rb').read().decode('utf-8')
start = d.find('static uint32_t pass_input(struct a7_lean_view*v,uint32_t id){')
end = d.find('}\n', start)
assert start > 0 and end > start
new = ('static uint32_t pass_input(struct a7_lean_view*v,uint32_t id){'
       'if(v&&v->report){v->report->action=id;v->report->action++;}'
       'return v->control&&v->control->report.active&&v->control->report.serial==v->serial&&'
       'mp_options_owns(id)?id:0x11012005u;}\n')
d = d[:start] + new + d[end + 2:]
open(P, 'wb').write(d.encode('utf-8'))
print('pass_input instrumented cleanly')
