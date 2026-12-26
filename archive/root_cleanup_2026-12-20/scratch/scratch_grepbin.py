import os, sys
root = sys.argv[1] if len(sys.argv) > 1 else '.'
needle = (sys.argv[2] if len(sys.argv) > 2 else 'dnflasha').encode()
maxsz = int(sys.argv[3]) if len(sys.argv) > 3 else 60 * 1024 * 1024
hits = []
for dp, dn, fn in os.walk(root):
    for f in fn:
        p = os.path.join(dp, f)
        try:
            if os.path.getsize(p) > maxsz:
                continue
            with open(p, 'rb') as fh:
                d = fh.read()
        except OSError:
            continue
        if needle in d:
            hits.append((p, d.count(needle)))
for p, n in hits:
    print(f'{n:4d} {p}')
print('total files', len(hits))
