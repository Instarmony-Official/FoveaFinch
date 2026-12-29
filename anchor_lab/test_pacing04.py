"""Actual wall-clock synthetic transport/authorization tests; no game data."""
import unittest,time
from .run04 import PacedProducer

def frames(offsets):
 return [{'index':i,'relativeMs':x,'goalAuthorized':True} for i,x in enumerate(offsets)]
class PacedFaults(unittest.TestCase):
 def test_bounded_latest_and_protected_checkpoint(self):
  fs=frames([0,12,24,36,48]);p=PacedProducer(fs,{i:bytes([i]) for i in range(5)},None,{0,3})
  p.start();p.worker.join(timeout=2.);self.assertFalse(p.worker.is_alive())
  a=p.next();b=p.next();self.assertIsNone(p.next());self.assertEqual((a[0]['index'],b[0]['index']),(3,4))
  self.assertEqual({x['index'] for x in p.dropped},{0,1,2});self.assertEqual({x['index'] for x in p.records},set(range(5)));p.close()
 def test_external_revoke_independent_of_frame_receipt(self):
  fs=frames([0,100]);p=PacedProducer(fs,{0:b'a',1:b'b'},25,{0,1});p.start();self.assertEqual(p.next()[0]['index'],0)
  time.sleep(.055);self.assertFalse(p.current_authorized());p.worker.join(timeout=2.);self.assertFalse(p.current_authorized());self.assertIsNotNone(p.revoke_event);p.close()
 def test_pending_slot_never_replayed_after_consumption(self):
  fs=frames([0,30]);p=PacedProducer(fs,{0:b'a',1:b'a'},None,{0,1});p.start();r1=p.next();r2=p.next();none=p.next();p.close()
  self.assertEqual((r1[0]['index'],r2[0]['index']),(0,1));self.assertIsNone(none);self.assertEqual(len(p.records),2);self.assertEqual(len(p.dropped),0)
 def test_checkpoint_and_ordinary_consumed_in_temporal_order(self):
  fs=frames([0,25,50,75]);p=PacedProducer(fs,{i:bytes([i]) for i in range(4)},None,{0,2});p.start();p.worker.join(timeout=2.);a=p.next();b=p.next();p.close()
  self.assertEqual((a[0]['index'],b[0]['index']),(2,3));self.assertLess(a[2],b[2])

def pacing_fault_matrix():
 cases=[]
 for name in ('test_bounded_latest_and_protected_checkpoint','test_external_revoke_independent_of_frame_receipt','test_pending_slot_never_replayed_after_consumption','test_checkpoint_and_ordinary_consumed_in_temporal_order'):
  r=unittest.TestResult();PacedFaults(name).run(r);cases.append({'case':name,'blocked':r.wasSuccessful(),'actualInputSent':False,'errors':len(r.errors)+len(r.failures)})
 return cases
if __name__=='__main__':unittest.main(verbosity=2)
