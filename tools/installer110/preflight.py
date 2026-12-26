from verify import *
for tool in ['python3','mcopy','mtype','mrd','mdel','mattrib','mdir','debugfs','e2fsck']:
    require(shutil.which(tool),tool)
for file in [lab.q,e/'run-fx241/card.img',d/'fixture15',Path.home()/'prism-research/emulators/qemu-a6400/run-a7r3.sh']:
    require(file.is_file(),str(file))
require(shutil.disk_usage(d).free>16*1024**3,'need 16 GiB free')
for f,h in [(d/'before.raw',baseline),
 (d/'release.so','d7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc'),
 (art/'profile','9c67e9bae493c5dbca092decb23b307b67ca5ea2f15210633b645a71ebec1570'),
 (Path('build/installer110/guard/guard.elf'),'11a10fc6d7e63211ac89ebadc97b735ee88e611b0f09fe2ed2119f9bb750e9f8'),
 (e/'inputs-tbvm101/INSTALLED.txt','5697adbfb160558da4dd07c4f725bfffb463c2312cc15abd2ac6ad0abc57d5b5')]:
    require(digest(f)==h,str(f))
print('QEMU fixture verified. Hardware transport unavailable.')
