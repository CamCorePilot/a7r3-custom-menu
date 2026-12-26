# -*- coding: utf-8 -*-
p = r'tools\svc\senser_session.py'
d = open(p, encoding='utf-8').read()
d = d.replace('(0xA7, 0xFA, 0xBC, 0xBF, 0xBD)', '(0xA7, 0xFA, 0xBC, 0xBF, 0xBD, 0xF9)')
open(p, 'w', encoding='utf-8').write(d)
print('allow 0xF9 occurrences:', d.count('0xF9'))

p2 = r'scratch_f910.py'
d2 = open(p2, encoding='utf-8').read()
old = 'body = codec.request(2, nonce, epoch, ui_tid, meta)'
new = 'packet = codec.request(2, nonce, epoch, ui_tid, meta)\nbody = packet[4:]'
assert d2.count(old) == 1
d2 = d2.replace(old, new)
open(p2, 'w', encoding='utf-8').write(d2)
print('prefix stripped:', 'packet[4:]' in d2)
