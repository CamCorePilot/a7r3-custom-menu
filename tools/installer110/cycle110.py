from verify import *
from pathlib import Path

def uninstall(src,stock):
    require(extract(src,15)==(root/'usr').read_bytes(),'unknown /usr changes')
    f=root/'uninstall.raw'
    require(not f.exists(),'duplicate image')
    run('cp','--sparse=always',src,f)
    put(f,15,extract(stock,15))
    vol=str(f)+'@@188743680'
    def cat(key):return run('mtype','-i',vol,'::/'+key)
    require(sha(cat('profile'))=='9c67e9bae493c5dbca092decb23b307b67ca5ea2f15210633b645a71ebec1570','foreign profile')
    folder='a7r3-startup-full-v14'
    files=['profile','guard_trace','a7r_trace.txt','a7r_menu_ok','a7r-'+nonce+'-entry.bin']
    files+=[folder+'/'+key for key in ('observer.lock','state.a','state.b','ready.bin','record.bin')]
    run('mattrib','-r','-i',vol,'::/'+folder+'/record.bin')
    for key in files:run('mdel','-i',vol,'::/'+key)
    run('mrd','-i',vol,'::/'+folder)
    return f

def cycle():
    lab.d=root
    store=Store(d/'backups110','qemu-'+name)
    with store.locked():
        initial=store.initialize(d/'before.raw',baseline)
        stock=store.image(initial['stock'])
        require(not root.exists(),'use a new isolated experiment tag')
        build()
        card=digest(root/'card.img')
        (root/'card.sha256').write_text(card)
        def start(image):
            lab.snap('trial',image)
            f=boot(name,'trial')
            ids=[verify(f,name,2)]
            for label,seq in [('cut',4),('recover',6)]:
                tag=name+label
                last=boot(tag,'trial',label=='cut')
                ident=verify(last,tag,seq)
                require(ident not in ids,'stale boot')
                ids.append(ident)
            return ids[-1]
        candidate=root/'candidate.raw'
        h=digest(candidate)
        require(store.trial(candidate,h,start)=='accepted','first install')
        require(store.trial(candidate,h,start)=='unchanged','duplicate install')
        print('repeat install unchanged',flush=True)
        last=root/(name+'recover.raw')
        restored=uninstall(last,stock)
        return finish(store,restored,stock,card)

def finish(store,restored,stock,card):
        def confirm(image):
            lab.snap('clean',image)
            tag=name+'clean'
            f=boot(tag,'clean')
            screen(tag,stockmenu)
            require(extract(f,15)==extract(stock,15),'uninstall drift')
            listing=run('mdir','-b','-i',str(f)+'@@188743680','::/').lower()
            require(not any(k in listing for k in [b'profile',b'guard_trace',b'a7r']),'residual')
            require(digest(root/'card.img')==card,'card changed')
            return 'stock-'+tag
        print('uninstall',store.trial(restored,digest(restored),confirm))
        print('same card SHA256',card)
if __name__=='__main__':
    try:cycle()
    except BaseException:
        st=Store(d/'backups110','qemu-'+name)
        if st.state.exists():
            with st.locked():
                print('retained verified host image',st.recover()['active'])
        raise
