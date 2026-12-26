from pathlib import Path
import os,sys,subprocess as sp,shutil
h=Path.home();e=h/'emu'; tag=sys.argv[1];r=e/('run-'+tag);r.mkdir();(r/'work').mkdir()
lab=Path(__file__).parent
img=lab/(sys.argv[2]+'.img')
assert img.is_file()
q=h/'prism-research/emulators/qemu-a6400'
script=q/('vm-'+tag+'.sh')
script.write_text((q/'run-a7r3.sh').read_text().replace('$Q/build/qemu-system-arm','$Q/build/qemu-vmmotor'))
card=lab/'card.img'
env=dict(os.environ,A6400_PACKAGED_DATA_DIR=str(e/'inputs-a7m3'),RECIPE='ilce_7m3',RUN_DIR=str(r/'work'),SERIAL='file:'+str(r/'serial.log'),TIMEOUT='1600',EMOUNT_LENS='fe50f18',PCIE_CARD_READER='0',QEMU_EXTRA=f'-drive if=none,id=a6400-sd,file={card},format=raw -qtest unix:{r}/qt.sock,server=on,wait=off -qtest-log /dev/null -icount shift={1},sleep=on -monitor unix:{r}/hmp.sock,server,nowait -d unimp -D {r}/unimp.log')
for key in list(env):
 if key.startswith('RM3_') or key=='QODER_2623_CLEAR':env.pop(key)
env.update(RM3_FOCUSLOG='1',RM3_LENSLOG='1')
env.update(RM3_HS='1',RM3_WIRE='1',SUBMICRO_LENS_POWER='1',VM_ENCODER='1',VM_SCALE='4')
env['PERSIST_EMMC_OVERLAY']=str(img)
with (r/'run.out').open('wb') as log:sys.exit(sp.call(['bash',str(script)],cwd=q,env=env,stdout=log,stderr=sp.STDOUT))
