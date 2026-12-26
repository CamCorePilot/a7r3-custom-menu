import hashlib, os, sys
root = sys.argv[1]
target = sys.argv[2]
h = hashlib.sha256(open(target, 'rb').read()).hexdigest()
md5 = hashlib.md5(open(target, 'rb').read()).hexdigest()
print('sha256', h, 'md5', md5, 'size', os.path.getsize(target))
needles = [h.encode(), h.upper().encode(), md5.encode(), md5.upper().encode()]
# also first-16-hex prefix forms
needles += [h[:16].encode(), h[:32].encode(), md5[:16].encode()]
hits = 0
for dp, dn, fn in os.walk(root):
    for f in fn:
        p = os.path.join(dp, f)
        try:
            if os.path.getsize(p) > 80 * 1024 * 1024:
                continue
            d = open(p, 'rb').read()
        except OSError:
            continue
        for n in needles:
            if n in d:
                print('HIT', p, n[:16])
                hits += 1
print('hits', hits)
