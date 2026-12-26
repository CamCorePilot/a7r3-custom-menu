"""Minimal read-only ext2 inspector for the A7R III /usr image.

Usage:
  python tools/ext2.py <img> ls <dir>
  python tools/ext2.py <img> ino <path>
  python tools/ext2.py <img> cat <path>
  python tools/ext2.py <img> stat <path>
"""
import struct, sys

class Ext2:
    def __init__(self, path):
        self.f = open(path, 'rb')
        sb = self.read(1024, 1024)
        self.sb = sb
        u = lambda o, fmt='<I': struct.unpack_from(fmt, sb, o)[0]
        self.inodes = u(0)
        self.blocks = u(4)
        self.free_blocks = u(12)
        self.free_inodes = u(16)
        self.first_data = u(20)
        self.block_size = 1024 << u(24)
        self.bpg = u(32)
        self.ipg = u(40)
        self.ino_size = struct.unpack_from('<H', sb, 88)[0]
        self.rev = u(76)
        self.state = struct.unpack_from('<H', sb, 58)[0]
        self.mtime = u(44)
        self.wtime = u(48)
        self.mnt_count = struct.unpack_from('<H', sb, 52)[0]
        self.lastcheck = u(64)
        self.incompat = u(96)
        self.rocompat = u(100)
        self.bgd_offset = (self.first_data + 1) * self.block_size
        self.groups = (self.blocks - self.first_data + self.bpg - 1) // self.bpg
        self.gd = []
        for i in range(self.groups):
            o = self.bgd_offset + i * 32
            blk_bitmap, ino_bitmap, ino_table, = struct.unpack_from('<III', self.read(o, 12), 0)
            freeb, freei, useddirs = struct.unpack_from('<HHH', self.read(o + 12, 6), 0)
            self.gd.append(dict(bb=blk_bitmap, ib=ino_bitmap, it=ino_table, freeb=freeb, freei=freei))

    def read(self, off, n):
        self.f.seek(off)
        return self.f.read(n)

    def block(self, n):
        return self.read(n * self.block_size, self.block_size)

    def inode(self, ino):
        g, idx = divmod(ino - 1, self.ipg)
        o = self.gd[g]['it'] * self.block_size + idx * self.ino_size
        b = self.read(o, 128)
        mode, uid, size, atime, ctime, mtime, dtime, gid, links, blocks512, flags = \
            struct.unpack_from('<HHIIIIIHHII', b, 0)
        bp = list(struct.unpack_from('<12I', b, 40)) + [struct.unpack_from('<I', b, 40 + 48 + i * 4)[0] for i in range(3)]
        return dict(ino=ino, mode=mode, uid=uid, gid=gid, size=size, links=links,
                    mtime=mtime, blocks512=blocks512, flags=flags, bp=bp, raw=b)

    def isdir(self, ino):
        return (ino['mode'] & 0xF000) == 0x4000

    def dirblocks(self, ino):
        if ino['size'] <= 12 * self.block_size:
            return [b for b in ino['bp'][:12] if b]
        # single indirect
        out = [b for b in ino['bp'][:12] if b]
        ind = ino['bp'][12]
        if ind:
            bs = self.block_size // 4
            for w in struct.unpack_from(f'<{bs}I', self.block(ind), 0):
                if w:
                    out.append(w)
        return out

    def listdir(self, ino):
        out = []
        for blk in self.dirblocks(ino):
            d = self.block(blk)
            o = 0
            while o + 8 <= len(d):
                n_in, rec_len, name_len, ftype = struct.unpack_from('<IHBB', d, o)
                if rec_len < 8 or o + rec_len > len(d):
                    break
                name = d[o + 8:o + 8 + name_len].decode('latin1') if n_in else ''
                out.append((name, n_in, ftype))
                o += rec_len
        return out

    def lookup(self, path):
        cur = self.inode(2)
        if path in ('/', ''):
            return cur
        for part in [p for p in path.split('/') if p]:
            found = None
            for name, n_in, ftype in self.listdir(cur):
                if name == part:
                    found = n_in
                    break
            if not found:
                raise FileNotFoundError(path)
            cur = self.inode(found)
        return cur

    def fileread(self, ino):
        n = ino['size']
        out = b''
        for b in self.dirblocks(ino):
            out += self.block(b)
            if len(out) >= n:
                break
        return out[:n]


def main():
    img = sys.argv[1]
    cmd = sys.argv[2]
    e = Ext2(img)
    if cmd == 'sb':
        print(f'blocks={e.blocks} block={e.block_size} free_blocks={e.free_blocks} '
              f'inodes={e.inodes} free_inodes={e.free_inodes} state={e.state} mnt={e.mnt_count}')
        return
    if cmd == 'ls':
        ino = e.lookup(sys.argv[3])
        rows = []
        for name, n_in, ftype in e.listdir(ino):
            if name in ('.', '..'):
                continue
            sub = e.inode(n_in)
            rows.append((n_in, oct(sub['mode']), sub['uid'], sub['gid'], sub['links'], sub['size'], name))
        for r in sorted(rows):
            print(f'{r[0]:8d} {r[1]:>8s} {r[2]:6d}:{r[3]:<6d} n{r[4]:<3d} {r[5]:10d} {r[6]}')
        return
    if cmd == 'stat':
        i = e.lookup(sys.argv[3])
        for k, v in i.items():
            if k in ('raw', 'bp'):
                continue
            print(f'  {k:10s} {v}')
        print('  bp', i['bp'])
        return
    if cmd == 'ino':
        i = e.lookup(sys.argv[3])
        print(i['ino'])
        return
    if cmd == 'cat':
        i = e.lookup(sys.argv[3])
        sys.stdout.buffer.write(e.fileread(i))
        return
    print('unknown cmd')

main()
