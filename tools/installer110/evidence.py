"""Recheck a completed QEMU run and save only the audit data and screenshots."""
import json
from verify import *
def audit():
    folder=Path('build/installer110')/name
    folder.mkdir(exist_ok=True,parents=True)
    report={}
    boots=set()
    for label,seq in [('',2),('cut',4),('recover',6),('clean',0)]:
        tag=name+label
        f=root/(tag+'.raw')
        data={'usr':sha(extract(f,15))}
        if seq:
            ident=verify(f,tag,seq)
            require(ident not in boots,'same boot')
            boots.add(ident)
            data.update(boot=ident,accepted=seq)
        else:
            screen(tag,stockmenu)
            require(data['usr']==sha(extract(d/'before.raw',15)),'uninstall')
        pic=root/(tag+'Menu.png')
        data['menu']=digest(pic)
        shutil.copyfile(pic,folder/((label or 'first')+'.png'))
        report[label or 'first']=data
    report['card']=digest(root/'card.img')
    require(report['card']==(root/'card.sha256').read_text(),'card drift')
    state=json.loads((d/'backups110'/('qemu-'+name)/'current.json').read_text())
    require(state['pending'] is None and state['active']==digest(root/'uninstall.raw') and state['stock']==baseline,'transaction incomplete')
    report['transaction']=state
    (folder/'evidence.json').write_text(json.dumps(report,indent=2))
    print('verified',folder)
if __name__=='__main__':audit()
