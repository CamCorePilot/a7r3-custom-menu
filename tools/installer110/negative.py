"""Negative control using the previously observed mismatched local fixture."""
from verify import *
import time
assert name.startswith('guard110neg')
root.mkdir()
lab.d=root
if os.environ.get('NEG_SOURCE'):
 source=os.environ['NEG_SOURCE']
 assert re.fullmatch('guard110[a-z0-9]+',source)
 src=root/'missing.raw'
 run('cp','--sparse=always',d/source/'candidate.raw',src)
 part=root/'fault15';part.write_bytes(extract(src,15))
 assert sha(run('debugfs','-R','cat /bin/a7r-boot-guard-v21.elf',part))=='11a10fc6d7e63211ac89ebadc97b735ee88e611b0f09fe2ed2119f9bb750e9f8'
 run('debugfs','-w','-R','rm /lib/liba7r_startup_full_v14.so',part)
 lab.check(part);put(src,15,part.read_bytes())
else:
 src=d/'guard110b/candidate.raw'
 require(digest(src)=='4f7c795e8455ba5789c289948c2e06f76b59a7816cc632d060c9aa4e72188848','bad negative fixture')
lab.snap('negative',src)
run('cp','--sparse=always',e/'run-fx241/card.img',root/'card.img')
shutil.copyfile(Path(__file__).with_name('vm_template.py'),root/'vm.py')
tag='life26'+name
proc=sp.Popen(['python3',str(root/'vm.py'),tag,'negative'],start_new_session=True)
r=e/('run-'+tag)
try:
 for _ in range(720):
  if proc.poll() is not None:break
  if (r/'run.out').exists() and lab.read(name)>=73000:break
  if (r/'serial.log').exists() and (r/'serial.log').read_bytes().count(b'Kernel command line:')>=2:break
  time.sleep(1)
 else:raise TimeoutError()
 print('last guest ms',lab.read(name))
finally:
 if proc.poll() is None:lab.ui.hmp(tag,['quit'],5)
 proc.wait(timeout=30)
f=lab.flat('result','negative')
part=root/'after15';part.write_bytes(extract(f,15))
lab.check(part)
print(run('mtype','-i',str(f)+'@@188743680','::guard_trace'))
print('IMDB',sha(run('debugfs','-R','cat /lib/libIMDB.so',part)))

rec=observer(read(f,'record.bin'))
require((rec['guard_code'],rec['guard_reason'],rec['readonly'],rec['restored'])==(2,5,1,1),'rollback not verified')
require(sha(run('debugfs','-R','cat /lib/libIMDB.so',part))=='0f4d6355c0f8903714f8af506da7c4d357c9d66ed725fbc9f344fe82c928a321','bad stock library')
lab.snap('rolled',f)
boot(name+'stock','rolled')
require(digest(root/(name+'stockMenu.png'))==stockmenu,'stock menu')
print('rollback verified')
