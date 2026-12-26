import os
import re

root = r'unpacked\firmware.tar_unpacked'
pats = [(re.compile(rb'Linux version [0-9][^\x00]{0,40}'), 'kernel'),
        (re.compile(rb'CXD9\d{4}'), 'soc'),
        (re.compile(rb'ILCE-[0-9A-Z]+'), 'model')]
for dp, dn, fn in os.walk(root):
    for f in fn:
        p = os.path.join(dp, f)
        try:
            if os.path.getsize(p) > 12_000_000:
                continue
            d = open(p, 'rb').read()
        except Exception:
            continue
        for pat, tag in pats:
            for m in pat.finditer(d):
                print('%-6s %-56s %s' % (tag, p.replace(root, '')[-56:], m.group(0)[:44].decode('latin1')))
