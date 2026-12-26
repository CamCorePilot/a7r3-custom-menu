import re, sys
p = sys.argv[1]
needle = sys.argv[2] if len(sys.argv) > 2 else 'dnflasha'
b = open(p, 'rb').read()
for m in re.finditer(re.escape(needle.encode()), b):
    s = max(0, m.start() - 300)
    e = min(len(b), m.end() + 300)
    chunk = b[s:e]
    strings = [x.decode() for x in re.findall(rb'[\x20-\x7e]{4,}', chunk)]
    print(f'--- hit @ {m.start():#x} ---')
    print(' | '.join(strings))
