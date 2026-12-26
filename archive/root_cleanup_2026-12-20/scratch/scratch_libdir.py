import sys
sys.path.insert(0, r'tools')
import importlib.util
spec = importlib.util.spec_from_file_location('e2', r'tools\ext2.py')
# tools/ext2.py runs main() on import; instead reimplement quickly by exec of class only
src = open(r'tools\ext2.py').read().split('def main()')[0]
ns = {}
exec(src, ns)
Ext2 = ns['Ext2']
e = Ext2(sys.argv[1] if len(sys.argv) > 1 else r'dumps\backup_nand\nflasha15.img')
lib = e.lookup('/lib')
print('lib inode', lib['ino'], 'size', lib['size'], 'blocks', [b for b in lib['bp'] if b])
for ino in (49385,):
    i = e.inode(ino)
    print(f'ino {ino} size {i["size"]} nlink {i["links"]} bp {i["bp"]}')
g, idx = divmod(49385 - 1, e.ipg)
print('group', g, 'index', idx, 'inode_table_block', e.gd[g]['it'], 'inode_off_in_table', idx * e.ino_size)
print('inode table byte offset', e.gd[g]['it'] * e.block_size + idx * e.ino_size)
# dir entries naming libIMDB
for blk in [b for b in lib['bp'] if b]:
    d = e.block(blk)
    o = 0
    while o + 8 <= len(d):
        n_in, rec_len, name_len, ftype = __import__('struct').unpack_from('<IHBB', d, o)
        if rec_len < 8 or o + rec_len > len(d):
            break
        nm = d[o + 8:o + 8 + name_len].decode('latin1') if n_in else ''
        if 'IMDB' in nm or 'a7r' in nm:
            print(f'block {blk} off {o} ino {n_in} name {nm}')
        o += rec_len
print('superblock free', e.free_blocks)
