import socket,sys,time,pathlib
tag=sys.argv[1]
s=socket.socket(socket.AF_UNIX)
s.settimeout(4)
s.connect(str(pathlib.Path.home()/'emu'/('run-'+tag)/'qt.sock'))
def send(x):
 s.sendall((x+'\n').encode())
 y=s.recv(256).decode().strip()
 if not y.startswith('OK'):raise Exception(y)
 return int(y.split()[1],16) if ' ' in y else 0
for ch in range(3):
 print(ch,[send('readw '+hex(0xf2404000+ch*256+j)) for j in [0x14,0x2c]])
for cmd in sys.argv[2:]:
 ch,step,count,delay=map(int,cmd.split(','))
 a=hex(0xf2404014+ch*256)
 for i in range(count):
  send('writew '+a+' '+hex((send('readw '+a)+step)&65535))
  time.sleep(delay/1000)
 print(ch,send('readw '+a))
