from pathlib import Path
import os, struct, subprocess as sp, sys, time, re
root=Path.home()/'a7r3proj'
name='fx226'
run=Path.home()/'emu'/('run-'+name)
assert not run.exists()
fifo=Path.home()/'emu'/'fx226.kfifo'
if fifo.exists(): fifo.unlink()
os.mkfifo(fifo)
env=dict(os.environ,RM3_NATIVE_PROBE='1',RM3_FOCUSLOG='1',RM3_LENSCAP='600000',QODER_2623_CLEAR='0',
         QODER_PLUGIN=str(Path.home()/'emu/rm3lab/build/watch32.so'),FX_INPUTS='inputs-fxdmf14')
env.pop('RM3_R8B',None)
p=sp.Popen(['bash','review_20261216/fx226_ble.sh',name],env=env,cwd=root)
data=open(root/'review_20261216'/'fx226_data.txt','w')
def log(*a):
    s=' '.join(str(x) for x in a)
    print(s,flush=True); data.write(s+'\n'); data.flush()
def rd(f):
    try: return (run/f).read_text(errors='replace')
    except OSError: return ''
def guest_s():
    ts=re.findall(r'T (\d+\.\d+) hb',rd('serial.log'))
    return float(ts[-1]) if ts else 0.0
def ble():
    return [l for l in rd('run.out').splitlines() if l.startswith('BLE ')]
def ble_t(l):
    return int(l.split()[1])
def fl():
    return [l for l in rd('run.out').splitlines() if re.search(r'(45 p4=|46 tgt=|FOCUS arrive|1D d1=)',l)]
def send(key,state):
    fd=os.open(str(fifo),os.O_WRONLY|os.O_NONBLOCK)
    os.write(fd,struct.pack('<4I',key,0,state,0)); os.close(fd)
def wait_ble(n,cap=15):
    t1=time.monotonic()
    while len(ble())<=n and time.monotonic()-t1<cap:
        if p.poll() is not None: break
        time.sleep(0.05)
    return len(ble())
def probe():
    n0=len(ble()); send(0,0)
    if wait_ble(n0)<=n0: return None,None
    m=re.search(r'pos=(-?\d+) target=(-?\d+)',ble()[-1])
    return (int(m.group(1)),int(m.group(2))) if m else (None,None)
ratio=3.1
def guest_hold(key,hold_ms):
    n0=len(ble()); send(key,1)
    if wait_ble(n0)<=n0: return None,'' 
    tp=ble_t(ble()[-1])
    cap_wall=hold_ms/1000.0*ratio*4+15
    t1=time.monotonic()
    while True:
        n1=len(ble()); send(0,0)
        if wait_ble(n1)<=n1: break
        t=ble_t(ble()[-1])
        if t-tp>=hold_ms or time.monotonic()-t1>cap_wall: break
    n2=len(ble()); send(key,0)
    wait_ble(n2)
    rel=ble()[-1] if len(ble())>n2 else ''
    return (ble_t(rel)-tp if rel else None), rel
t0=time.monotonic()
while guest_s()<12.0 and time.monotonic()-t0<900:
    if p.poll() is not None: sys.exit('early %s'%p.returncode)
    time.sleep(1)
log('liveview guest_s=',guest_s())
g1=guest_s(); w1=time.monotonic()
time.sleep(25)
g2=guest_s(); w2=time.monotonic()
ratio=(w2-w1)/max(g2-g1,0.001)
log('clock ratio wall/guest=',round(ratio,2))
log('PASSIVE ble n=',len(ble()),'focuslog n=',len(fl()))
for l in fl()[:8]: log(' A|',l)
NEAR=0x1c00000a; FAR=0x1c000009
for kn,key,sgn in (('NEAR',NEAR,-1),('FAR',FAR,1)):
    for hold in (400,1200,2500):
        for rep in (1,2):
            (p0,tg0)=probe()
            ge,rel=guest_hold(key,hold)
            time.sleep(3)
            (p1,tg1)=probe()
            ok=(p1>p0) if sgn>0 else (p1<p0)
            log(kn,'hold',hold,'rep',rep,'guest_ms',ge,'pos0',p0,'pos1',p1,
                'delta',(p1-p0) if None not in (p0,p1) else None,'sign_ok',ok if None not in (p0,p1) else None)
            log(' rel|',rel)
(pos0,_)=probe()
geF,relF=guest_hold(FAR,30000)
time.sleep(4)
(posF,_)=probe()
log('BND FAR long guest_ms',geF,'pos',pos0,'->',posF,'rel|',relF)
geN,relN=guest_hold(NEAR,30000)
time.sleep(4)
(posN,_)=probe()
log('BND NEAR long guest_ms',geN,'pos',posF,'->',posN,'rel|',relN)
time.sleep(5)
log('final focuslog n=',len(fl()))
for l in fl()[-12:]: log(' Z|',l)
sp.run(['python3','tools/emu/emu_ui.py',name,'hmp','quit'],cwd=root,capture_output=True,text=True,timeout=180)
try: p.wait(timeout=120)
except sp.TimeoutExpired: p.kill(); p.wait()
data.close()
log('done rc=',p.returncode)
