from journals import *
from journal_decode import observer
from store import Store,digest,require
baseline='8b53a7616b19abd1e61063fe39744422bbeb0c6b8c5b3badeb79745eb57a7557'
menu='bfd8dfbc3f4e3b63e52111fe3fca162409b9db2fa836862013c9cac53082fa5f'
stockmenu='97f37d739b9007c1ed604c36dd54d878efa7e7747140ff406302075d96bf6c2a'
def screen(tag,expected):
 require(digest(root/(tag+'Menu.png'))==expected,'unexpected menu')
 require(b'Kernel panic' not in (e/('run-life26'+tag)/'serial.log').read_bytes(),'panic')
 require(run('mtype','-i',str(root/'card.img')+'@@1048576','::PHOTO.JPG')==b'QEMU card preservation marker','card marker lost')
def verify(f,tag,seq):
 screen(tag,menu)
 rows=[gx(read(f,k),expected_nonce=nonce) for k in ('state.a','state.b','ready.bin')]
 require(all(row['valid_content'] for row in rows),'bad guard record')
 a,b=sorted(rows[:2],key=lambda r:r['seq'])
 ready=rows[2]
 require([a['phase'],b['phase'],ready['phase']]==[1,2,4],'guard not accepted')
 require([a['seq'],b['seq'],ready['seq']]==[seq-1,seq,1],'stale sequence')
 require([a['code'],b['code'],ready['code']]==[0,0,0x3110f20e],'build mismatch')
 require(len({r['boot'] for r in rows})==1,'wrong boot')
 if seq==2:
  rec=observer(read(f,'record.bin'))
  require(rec['boot']==b['boot'] and rec['nonce']==nonce and rec['guard_code']==1 and rec['ready']==rec['readonly']==1 and not any(rec[k] for k in ('status','journal_error','guard_reason','restored')),'observer mismatch')
 require(extract(f,15)==(root/'usr').read_bytes(),'usr changed')
 print(tag,'ACCEPTED',seq,b['boot'],flush=True)
 return b['boot']
if __name__=='__main__':verify(root/(name+'.raw'),name,2)
