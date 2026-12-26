from pathlib import Path
p=Path('/home/a7r3/emu/fx224-src/menu-ui/product.c')
s=p.read_text()
a=' wait4_(-1,(int*)0,1);   /* reap zombie fork children (WNOHANG) */\n'
assert s.count(a)==1, s.count(a)
p.write_text(s.replace(a,''))
print('removed wait4_ line')