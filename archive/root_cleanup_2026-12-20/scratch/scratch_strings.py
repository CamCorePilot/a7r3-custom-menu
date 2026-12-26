import re, sys
p = sys.argv[1]
b = open(p, 'rb').read()
print('size', len(b))
for m in re.finditer(rb'[\x20-\x7e]{5,}', b):
    print(f'{m.start():06x} {m.group().decode()}')
