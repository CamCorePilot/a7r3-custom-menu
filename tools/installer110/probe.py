from pathlib import Path
import sys,os,subprocess as sp,shutil,hashlib,re
if not __debug__:raise RuntimeError('optimized mode disabled')
import lab
from lab import run,sha,extract,put,check,e,d
art=Path('dumps/deploy/artifacts')
name=os.environ.get('LAB_TAG','guard110c')
assert re.fullmatch('guard110[a-z0-9]+',name)
root=d/name
standby='/lib/libIMDB.a7r-stock-a7b3c5d9e1f2040618283a4c5e6f7081.so'
def build():
 root.mkdir()
 stock=d/'before.raw'
 assert sha(extract(stock,15))=='d5577cbce73c49a36659d1c4afe34e68bad85348ea16492584bb48f56059a9de'
 f=root/'candidate.raw'
 run('cp','--sparse=always',stock,f)
 part=root/'usr'
 part.write_bytes(extract(stock,15))
 def edit(cmd):run('debugfs','-w','-R',cmd,part)
 def read(path):return run('debugfs','-R','cat '+path,part)
 def add(path,data,h,mode):
  assert sha(data)==h
  tmp=root/'input';tmp.write_bytes(data)
  edit(f'write {tmp} {path}')
  for k,v in [('mode','0100'+mode),('uid',57285),('gid',1000)]:edit(f'sif {path} {k} {v}')
  assert read(path)==data
 original='/lib/libIMDB.so'
 edit('ln '+original+' '+standby);edit('unlink '+original)
 assert sha(read(standby))=='0f4d6355c0f8903714f8af506da7c4d357c9d66ed725fbc9f344fe82c928a321'
 assert sha((e/'inputs-tbvm101/INSTALLED.txt').read_bytes())=='5697adbfb160558da4dd07c4f725bfffb463c2312cc15abd2ac6ad0abc57d5b5'
 for line in (e/'inputs-tbvm101/INSTALLED.txt').read_text().splitlines():
  h,path,_,mode=line.split()
  assert re.fullmatch('/lib/[a-zA-Z0-9_.]+',path)
  data=run('debugfs','-R','cat '+path,d/'fixture15')
  if 'menu_product' in path:
   data=(d/'release.so').read_bytes();h='d7e8a377213d85e1488156ec4a396372e654ac55a9b7c6dfd9c379ed3ae606dc'
  add(path,data,h,mode[-3:])
 guard='a7r-boot-guard-v21.elf'
 add('/bin/'+guard,Path('build/installer110/guard/guard.elf').read_bytes(),'11a10fc6d7e63211ac89ebadc97b735ee88e611b0f09fe2ed2119f9bb750e9f8','555')
 check(part)
 lab.d=root
 put(f,15,part.read_bytes())
 profile=art/'profile'
 assert profile.read_bytes()==Path('src/a7r3-boot-runtime/boot-guard/profile').read_text().encode()
 run('mcopy','-i',str(f)+'@@188743680',profile,'::profile')
 lab.snap('test',f)
 run('cp','--sparse=always',e/'run-fx241/card.img',root/'card.img')
 sentinel=root/'PHOTO.JPG';sentinel.write_bytes(b'QEMU card preservation marker')
 run('mcopy','-i',str(root/'card.img')+'@@1048576',sentinel,'::PHOTO.JPG')
def boot(tag,disk,cut=False):
 lab.d=root;lab.p=root
 shutil.copyfile(Path(__file__).with_name('vm_template.py'),root/'vm.py')
 lab.boot(tag,disk,cut)
 f=lab.flat(tag,disk)

 return f
if __name__=='__main__':
 build();boot(name,'test')

