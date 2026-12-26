from pathlib import Path
import shutil,subprocess,sys
dst=Path('build/installer110/guard')
shutil.copytree('src/a7r3-boot-runtime/boot-guard',dst,dirs_exist_ok=True)
identity=bytes.fromhex('a7b3c5d9e1f2040618283a4c5e6f7081')
(dst/'identity.h').write_text('static const unsigned char installation[16]={'+','.join(map(str,identity))+'};\n')
source=dst/'boot_guard.c'
text=source.read_text()
key='int lock=openat(dir,"observer.lock",O_RDWR|O_CREAT|O_NOFOLLOW|O_CLOEXEC,0600);struct stat st;'
assert text.count(key)==1
source.write_text(text.replace(key, """
 /* Zero-length locks lose mode on the emulated Sony FAT after remount.
  * Only initialize a new inode. Never relax metadata checks on reuse. */
 int lock=openat(dir,"observer.lock",O_RDWR|O_CREAT|O_EXCL|O_NOFOLLOW|O_CLOEXEC,0600);
 struct stat st;
 if(lock>=0){
   if(write(lock,"L",1)!=1||fchmod(lock,0600)||fsync(lock)||fsync(dir)){
     close(lock);close(dir);return 17;
   }
 }else if(errno==EEXIST){
   lock=openat(dir,"observer.lock",O_RDWR|O_NOFOLLOW|O_CLOEXEC,0600);
 }
 """))
zig=next(Path('tools/zig').glob('*/zig.exe'))
subprocess.run([sys.executable,dst/'build.py','--zig',zig,'--output',dst/'guard.elf'],check=True)
