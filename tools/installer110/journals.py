import sys
sys.path.insert(0,'src/a7r3-boot-runtime/boot-guard')
from journal_decode import gx
from probe import *
nonce='a7b3c5d9e1f2040618283a4c5e6f7081'
def read(f,k):return run('mtype','-i',str(f)+'@@188743680','::/a7r3-startup-full-v14/'+k)
def show(f):
 for k in ['state.a','state.b','ready.bin']:
  try:b=read(f,k)
  except sp.CalledProcessError:continue
  row=gx(b,expected_nonce=nonce)
  print(k,{i:row[i] for i in ['phase_name','seq','boot','nonce','code','errors','pid','candidate']})
if __name__=='__main__':show(root/(sys.argv[1]+'.raw'))
