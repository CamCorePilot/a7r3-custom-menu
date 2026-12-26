P = r'src\a7r3-native-ui\menu-ui\product.c'
d = open(P, 'rb').read().decode('utf-8')
a = 's.r.stock.attempted=1;s.r.stock.returned=s.probe_nav.status;s.r.stock.exception=s.probe_nav.caught_exception;'
b = 's.stock.attempted=1;s.stock.returned=s.probe_nav.status;s.stock.exception=s.probe_nav.caught_exception;'
c = 's.r.diagnostic.stage=why;'
e = 's.diagnostic.report.stage=why;'
assert d.count(a) == 1 and d.count(c) == 1, (d.count(a), d.count(c))
d = d.replace(a, b).replace(c, e)
open(P, 'wb').write(d.encode('utf-8'))
print('patched report sources')
