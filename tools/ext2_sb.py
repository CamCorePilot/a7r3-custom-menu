import struct, sys, datetime

def sb(p):
    with open(p, 'rb') as f:
        f.seek(1024)
        b = f.read(1024)
    u = lambda o, fmt='<I': struct.unpack_from(fmt, b, o)[0]
    d = {}
    d['inodes_count'] = u(0)
    d['blocks_count'] = u(4)
    d['r_blocks_count'] = u(8)
    d['free_blocks_count'] = u(12)
    d['free_inodes_count'] = u(16)
    d['first_data_block'] = u(20)
    d['log_block_size'] = u(24)
    d['log_frag_size'] = struct.unpack_from('<i', b, 28)[0]
    d['blocks_per_group'] = u(32)
    d['frags_per_group'] = u(36)
    d['inodes_per_group'] = u(40)
    d['mtime'] = u(44)
    d['wtime'] = u(48)
    d['mnt_count'] = struct.unpack_from('<H', b, 52)[0]
    d['max_mnt_count'] = struct.unpack_from('<h', b, 54)[0]
    d['magic'] = struct.unpack_from('<H', b, 56)[0]
    d['state'] = struct.unpack_from('<H', b, 58)[0]
    d['errors'] = struct.unpack_from('<H', b, 60)[0]
    d['minor_rev'] = struct.unpack_from('<H', b, 62)[0]
    d['lastcheck'] = u(64)
    d['checkinterval'] = u(68)
    d['creator_os'] = u(72)
    d['rev_level'] = u(76)
    d['def_resuid'] = struct.unpack_from('<H', b, 80)[0]
    d['def_resgid'] = struct.unpack_from('<H', b, 82)[0]
    d['first_ino'] = u(84)
    d['inode_size'] = struct.unpack_from('<H', b, 88)[0]
    d['block_group_nr'] = struct.unpack_from('<H', b, 90)[0]
    d['feature_compat'] = u(92)
    d['feature_incompat'] = u(96)
    d['feature_ro_compat'] = u(100)
    d['uuid'] = b[104:120].hex()
    d['volume_name'] = b[120:136].rstrip(b'\0').decode('latin1')
    d['last_mounted'] = b[136:200].rstrip(b'\0').decode('latin1')
    d['algo_bitmap'] = u(200)
    d['prealloc_blocks'] = u(204)
    d['prealloc_dir_blocks'] = struct.unpack_from('<H', b, 208)[0]
    bs = 1024 << d['log_block_size']
    d['block_size'] = bs
    d['fs_bytes'] = d['blocks_count'] * bs
    d['data_bytes'] = (d['blocks_count'] - d['first_data_block']) * bs
    d['free_bytes'] = d['free_blocks_count'] * bs
    return d

for p in sys.argv[1:]:
    d = sb(p)
    print('===', p)
    for k, v in d.items():
        if k in ('mtime', 'wtime', 'lastcheck'):
            print(f'  {k:20s} {v} ({datetime.datetime.utcfromtimestamp(v) if 0 < v < 2**31 else "-"})')
        elif isinstance(v, int) and k.endswith(('_count', '_bytes', 'blocks')):
            print(f'  {k:20s} {v}  ({v/1e6:.1f}M)')
        else:
            print(f'  {k:20s} {v}')
