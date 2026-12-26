import struct

b = open(r'dumps\s1\superblock.bin', 'rb').read()
u = lambda o, f='<I': struct.unpack_from(f, b, o)[0]
print('inodes', u(0), 'blocks', u(4), 'free_blocks', u(12), 'free_inodes', u(16),
      'first_data', u(20), 'log_bs', u(24), 'bpg', u(32), 'ipg', u(40))
print('mnt_count', struct.unpack_from('<H', b, 52)[0], 'state', struct.unpack_from('<H', b, 58)[0],
      'wtime', u(48), 'mtime', u(44), 'lastcheck', u(64))
print('inode_size', struct.unpack_from('<H', b, 88)[0], 'rev', u(76))

def inode(raw, off):
    mode, uid, size, at, ct, mt, dt, gid, links, blocks512, flags = struct.unpack_from('<HHIIIIIHHII', raw, off)
    bp = list(struct.unpack_from('<12I', raw, off + 40))
    bp += list(struct.unpack_from('<3I', raw, off + 40 + 48))
    return dict(mode=oct(mode), uid=uid, gid=gid, size=size, links=links, mtime=mt, blocks512=blocks512, bp=bp)

for name, path, off in (('49345 /lib', r'dumps\s1\i49345_block.bin', 0),
                        ('49385 libIMDB', r'dumps\s1\i49385_block.bin', 5120 % 1024)):
    raw = open(path, 'rb').read()
    i = inode(raw, off)
    print(name, {k: v for k, v in i.items() if k != 'bp'})
    print('   bp', [x for x in i['bp'] if x])
