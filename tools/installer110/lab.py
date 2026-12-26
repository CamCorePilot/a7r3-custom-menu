"""Offline QEMU-only fixture validation. Never opens physical devices."""
from pathlib import Path
import subprocess as sp,sys,time,hashlib,os,re,signal,shutil
sys.path.insert(0,'tools/emu')
import emu_ui as ui
p=Path(__file__).resolve().parent
e=Path.home()/'emu'; d=e/'life26'; q=Path.home()/'sony-a6400-qemu-11.1.3/build/qemu-img'
def run(*a):return sp.check_output(a,stderr=sp.PIPE,stdin=sp.DEVNULL,timeout=120)
def sha(x):return hashlib.sha256(x).hexdigest()
def extract(f,part):
 with f.open('rb') as h:
  h.seek((736 if part==15 else 180)<<20)
  data=h.read((300 if part==15 else 12)<<20)
  assert len(data)==(300 if part==15 else 12)<<20
  return data
def put(f,part,b):
 assert f.parent==d and not f.is_symlink() and f.suffix=='.raw'
 with f.open('r+b') as h:
  h.seek((736 if part==15 else 180)<<20);h.write(b);h.flush();os.fsync(h.fileno())
 assert extract(f,part)==b
def snap(tag,base):
 f=d/(tag+'.img')
 assert not f.exists()
 run(q,'create','-f','qcow2','-F','raw','-b',base,f)
def flat(tag,src):
 f=d/(tag+'.raw');assert not f.exists()
 run(q,'check',d/(src+'.img'))
 run(q,'convert','-O','raw',d/(src+'.img'),f)
 return f
def read(tag):
 r=e/('run-life26'+tag)
 with (r/'run.out').open('rb') as h:
  h.seek(max(0,h.seek(0,2)-32768));ts=re.findall(rb'WIRE (\d+) ',h.read())
 return int(ts[-1]) if ts else 0
def boot(tag,disk,cut=False):
 name='life26'+tag;r=e/('run-'+name)
 assert not r.exists()
 proc=sp.Popen(['python3',str(p/'vm.py'),name,disk],start_new_session=True)
 try:run_guest(tag,cut,name,r,proc)
 finally:
  if proc.poll() is None:
   try:ui.hmp(name,["quit"],5)
   except Exception:pass
   try:os.killpg(proc.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   proc.wait(timeout=30)
def run_guest(tag,cut,name,r,proc):
 for _ in range(660):
  if proc.poll() is not None:raise RuntimeError(tag+' exited')
  if (r/'run.out').exists() and read(tag)>=20500:break
  time.sleep(1)
 else:raise RuntimeError(tag+' boot timeout')
 print(tag,read(tag),ui.shot(name,str(d/(tag+'.png'))),flush=True)
 ui.keys(name,['m'],1)
 for _ in range(90):
  if read(tag)>23500:break
  time.sleep(1)
 print(tag,read(tag),ui.shot(name,str(d/(tag+'Menu.png'))),flush=True)
 serial=(r/'serial.log').read_bytes()
 print(tag,'panic',b'Kernel panic' in serial,flush=True)
 if cut:
  matches=[]
  for z in Path('/proc').glob('[0-9]*/cmdline'):
   try:
    pid=int(z.parent.name)
    if os.getsid(pid)==proc.pid and (str(r/'hmp.sock').encode()+b',') in z.read_bytes() and (z.parent/'comm').read_text().strip()=='qemu-vmmotor':
     matches.append(pid)
   except (FileNotFoundError,PermissionError,ProcessLookupError):continue
  assert len(matches)==1
  os.kill(matches[0],signal.SIGKILL)
 else:ui.hmp(name,['quit'],5)
 proc.wait(timeout=30)
 time.sleep(1)
def check(img):
 print(img.name,run('e2fsck','-fn',img).decode().splitlines()[-1],flush=True)

