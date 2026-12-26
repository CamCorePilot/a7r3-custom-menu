import re, hashlib, os, subprocess, sys

OUT = os.path.expanduser('~/emu/inputs-fx225')
BOOT = 8 << 20
P15 = 763363328 + BOOT
P15LEN = 314572800
SKIP = P15 >> 20
COUNT = P15LEN >> 20
DBG = '/usr/sbin/debugfs'

def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()

writes = []
with open(os.path.join(OUT, 'debugfs.cmds')) as f:
    for line in f:
        line = line.strip()
        if line.startswith('write '):
            parts = line.split()
            writes.append((parts[1], parts[2]))
assert writes, 'no write lines'

img = os.path.join(OUT, 'emmc.img')
p15 = '/tmp/p15_fx225.img'
assert os.path.getsize(img) >= (SKIP + COUNT) << 20, 'emmc too small'
subprocess.run(['dd', 'if=' + img, 'of=' + p15, 'bs=1M', 'skip=' + str(SKIP), 'count=' + str(COUNT), 'status=none'], check=True)
subprocess.run([DBG, '-R', 'stat /lib/libIMDB.so', p15], check=True, stdout=subprocess.DEVNULL)

rc = subprocess.run([DBG, '-w', '-f', os.path.join(OUT, 'debugfs.cmds'), p15]).returncode
print('debugfs rc =', rc)

ok = True
inst = []
for src, dest in writes:
    src_sha = sha(src)
    cat = subprocess.run([DBG, '-R', 'cat ' + dest, p15], stdout=subprocess.PIPE, check=True).stdout
    got = hashlib.sha256(cat).hexdigest()
    if got == src_sha:
        print('OK   ' + dest)
    else:
        ok = False
        print('DIFF ' + dest, got, src_sha)
    st = subprocess.run([DBG, '-R', 'stat ' + dest, p15], stdout=subprocess.PIPE, check=True).stdout.decode()
    m = re.search(r'Mode: *0*([0-7]+)', st)
    mode = m.group(1) if m else '555'
    inst.append(src_sha + '  ' + dest + '  mode 0' + mode)

if not ok:
    sys.exit('injection verification failed')

subprocess.run(['/usr/sbin/e2fsck', '-fy', p15], stdout=subprocess.DEVNULL)
subprocess.run(['dd', 'if=' + p15, 'of=' + img, 'bs=1M', 'seek=' + str(SKIP), 'conv=notrunc', 'status=none'], check=True)
with open(os.path.join(OUT, 'INSTALLED.txt'), 'w') as f:
    f.write('\n'.join(inst) + '\n')
subprocess.run('dd if=' + img + ' bs=1M skip=' + str(SKIP) + ' count=' + str(COUNT) + ' status=none | cmp - ' + p15, shell=True, check=True)
print('splice verified')
os.remove(p15)
