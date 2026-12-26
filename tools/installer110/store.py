"""WSL test images only. Host crash recovery, not a camera transport."""
import os,fcntl,json,hashlib,tempfile,shutil,re
from pathlib import Path
from contextlib import contextmanager

def require(ok,why):
    if not ok: raise ValueError(why)

def digest(path):
    require(path.is_file() and not path.is_symlink(),'regular image required')
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()

class Store:
    def __init__(self,folder,device):
        require(re.fullmatch('qemu-[a-z0-9-]+',device),'unknown simulator')
        self.dir=Path(folder)/device
        self.dir.mkdir(parents=True,exist_ok=True)
        self.device=device
        self.state=self.dir/'current.json'

    @contextmanager
    def locked(self):
        with (self.dir/'lock').open('a+') as f:
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            yield self

    def sync(self):
        fd=os.open(self.dir,os.O_DIRECTORY)
        try: os.fsync(fd)
        finally: os.close(fd)

    def image(self,h):
        require(re.fullmatch('[a-f0-9]{64}',h),'digest')
        p=self.dir/(h+'.raw')
        require(digest(p)==h,'backup or image mismatch')
        return p

    def save(self,src,expected):
        require(digest(src)==expected,'unexpected input')
        dst=self.dir/(expected+'.raw')
        if not dst.exists():
            require(shutil.disk_usage(self.dir).free>src.stat().st_size+16777216,'space')
            with tempfile.NamedTemporaryFile(dir=self.dir,delete=False) as f:
                tmp=Path(f.name)
                try:
                    with src.open('rb') as reader: shutil.copyfileobj(reader,f,1024*1024)
                    f.flush();os.fsync(f.fileno())
                    require(digest(tmp)==expected,'readback')
                    tmp.chmod(0o400)
                    os.replace(tmp,dst);self.sync()
                finally: tmp.unlink(missing_ok=True)
        self.image(expected)

    def write(self,state):
        with tempfile.NamedTemporaryFile(dir=self.dir,delete=False) as f:
            tmp=Path(f.name)
            try:
                f.write(json.dumps(state,sort_keys=True).encode())
                f.flush();os.fsync(f.fileno())
                os.replace(tmp,self.state);self.sync()
            finally: tmp.unlink(missing_ok=True)

    def recover(self):
        s=json.loads(self.state.read_text())
        require(s['device']==self.device,'device mismatch')
        self.image(s['stock']);self.image(s['active'])
        if s['pending'] is not None:
            s['pending']=None
            self.write(s)
        return s

    def initialize(self,stock,h):
        if not self.state.exists():
            self.save(stock,h)
            self.write(dict(device=self.device,stock=h,active=h,pending=None,boots=[]))
        s=self.recover()
        require(s['stock']==h,'different baseline')
        return s

    def trial(self,src,h,verify):
        s=self.recover()
        if h==s['active']:return 'unchanged'
        self.save(src,h)
        s['pending']=h;self.write(s)
        boot=verify(self.image(h))
        require(isinstance(boot,str) and boot and boot not in s['boots'],'no fresh evidence')
        self.image(h);self.image(s['stock'])
        s.update(active=h,pending=None,boots=s['boots']+[boot])
        self.write(s)
        return 'accepted'
