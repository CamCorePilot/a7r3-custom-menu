import sys
img = sys.argv[1]
ref = sys.argv[2] if len(sys.argv) > 2 else None
b = bytearray(open(img, 'rb').read())
print('size', len(b))
# ext2 superblock magic at offset 0x438 within each 1024-byte sb
hits = []
i = b.find(b'\x53\xef')
while i != -1:
    if (i - 0x438) % 1024 == 0:
        hits.append(i - 0x438)
    i = b.find(b'\x53\xef', i + 1)
print('superblock candidates at', [hex(h) for h in hits])
if ref:
    pat = open(ref, 'rb').read(64)
    print('ref64', pat.hex())
    j = b.find(pat)
    pos = []
    while j != -1:
        pos.append(hex(j))
        j = b.find(pat, j + 1)
    print('ref prefix hits', pos[:20], 'n=', len(pos))
# also check high area for non-zero content
import collections
for start in (209715200, 209716224, 250000000, 300000000):
    chunk = b[start:start + 4096]
    nz = sum(1 for x in chunk if x)
    print(f'@{start}: nonzero {nz}/4096 first32 {bytes(chunk[:32]).hex()}')
