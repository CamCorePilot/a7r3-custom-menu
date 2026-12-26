P = r'scratch_f910.py'
d = open(P, encoding='utf-8').read()
d = d.replace("inode, mode_s, uid, gid = int(ls[0]), ls[1], int(ls[2]), int(ls[3])",
              "inode, mode_s, uid, gid = int(ls[0]), ls[1], int(ls[3]), int(ls[4])")
d = d.replace("mode = int(mode_s[1:], 8)",
              "mode = 0\nfor i, ch in enumerate(mode_s[1:]):\n    if ch in 'rwx':\n        mode |= {'r': 4, 'w': 2, 'x': 1}[ch] << (8 - (i // 3) * 3 - (i % 3))")
open(P, 'w', encoding='utf-8').write(d)
print('fixed mode/uid/gid parse')
