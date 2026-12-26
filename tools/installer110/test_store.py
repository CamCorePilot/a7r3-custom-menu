import unittest,tempfile,os
from pathlib import Path
from unittest.mock import patch
from store import Store,digest
class Tests(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
  self.d=Path(tmp.name);self.s=Store(self.d,'qemu-a')
  self.a=self.d/'a';self.a.write_bytes(b'original')
  self.b=self.d/'b';self.b.write_bytes(b'new')
  self.old=digest(self.a);self.new=digest(self.b)
  self.s.initialize(self.a,self.old)
 def apply(self,fn=lambda p:'boot1'):return self.s.trial(self.b,self.new,fn)
 def test_cycle(self):
  self.assertEqual(self.apply(),'accepted')
  self.assertEqual(self.apply(),'unchanged')
  self.s.trial(self.a,self.old,lambda p:'boot2')
  self.assertEqual(self.s.recover()['active'],self.old)
 def test_process_loss(self):
  pid=os.fork()
  if pid==0:self.apply(lambda p:os._exit(44));os._exit(1)
  self.assertEqual(os.waitstatus_to_exitcode(os.waitpid(pid,0)[1]),44)
  self.assertEqual(self.s.recover()['active'],self.old)
  self.assertEqual(self.apply(),'accepted')
 def test_no_ready(self):
  with self.assertRaises(ValueError):self.apply(lambda p:None)
  self.assertEqual(self.s.recover()['active'],self.old)
 def test_stale(self):
  self.apply()
  with self.assertRaises(ValueError):self.s.trial(self.a,self.old,lambda p:'boot1')
  self.assertEqual(self.s.recover()['active'],self.new)
 def test_backup_damage(self):
  self.s.image(self.old).unlink()
  with self.assertRaises(ValueError):self.apply()
 def test_space(self):
  with patch('shutil.disk_usage') as disk:
   disk.return_value.free=0
   with self.assertRaises(ValueError):self.apply()
  self.assertEqual(self.s.recover()['active'],self.old)
 def test_readonly(self):
  with patch('os.replace',side_effect=PermissionError):
   with self.assertRaises(PermissionError):self.apply()
  self.assertEqual(self.s.recover()['active'],self.old)
 def test_wrong_device(self):
  s=Store(self.d,'qemu-b');s.state.write_bytes(self.s.state.read_bytes())
  with self.assertRaises(ValueError):s.recover()
 def test_lock(self):
  with self.s.locked():
   with self.assertRaises(BlockingIOError):
    with self.s.locked():pass
 def test_wrong_hash(self):
  self.b.write_bytes(b'changed')
  with self.assertRaises(ValueError):self.apply()
if __name__=='__main__':unittest.main()
