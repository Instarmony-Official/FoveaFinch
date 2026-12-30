"""Development and authorization faults, no held-out data."""
import unittest,time,cv2,numpy as np
from .geometry05 import Geometry,propose,iou
from .roi05 import RoiAnchorTracker
from .tracker03 import IdentityLease
from .test_tracker02 import image,box,visible_box

def geo(x,y):return Geometry(box(x,y),np.ones((36,44),np.uint8)*255,.9,'synthetic_exact_mask',1,None,{})
class RoiDev(unittest.TestCase):
 def test_incremental_fast_motion(self):
  t=RoiAnchorTracker(image(50,80),geo(50,80),0.)
  for i in range(1,15):
   x,y=50+8*i,80+2*i;e,r=t.update(image(x,y),20.*i)
   self.assertIsNotNone(e,(i,r));self.assertGreaterEqual(iou(e.box,box(x,y)),.8)
 def test_stationary_retired_same_place_cannot_reopen(self):
  t=RoiAnchorTracker(image(60,90),geo(60,90),0.);self.assertIsNotNone(t.update(image(60,90),20.)[0]);self.assertIsNone(t.update(image(),40.)[0]);self.assertTrue(t.closed)
  self.assertIsNone(t.update(image(60,90),60.)[0]);self.assertIsNone(t.update(image(74,90),80.)[0])
 def test_far_new_copy_not_rebound(self):
  t=RoiAnchorTracker(image(60,90),geo(60,90),0.);self.assertIsNotNone(t.update(image(60,90),20.)[0]);self.assertIsNone(t.update(image(260,140),40.)[0]);self.assertTrue(t.closed)
 def test_edge_continuity_and_exit(self):
  t=RoiAnchorTracker(image(398,120),geo(398,120),0.)
  for i,x in enumerate((410,422,434,446,458),1):
   e,r=t.update(image(x,120),20.*i);self.assertIsNotNone(e,(x,r));self.assertGreaterEqual(iou(e.box,visible_box(x,120)),.55)
  self.assertIsNone(t.update(image(486,120,distractor=(380,120)),140.)[0]);self.assertTrue(t.closed)
 def test_deadline_blocks_proposal(self):
  t=RoiAnchorTracker(image(70,90),geo(70,90),0.);e,r=t.update(image(72,90),20.,deadline_ns=time.perf_counter_ns()-1)
  self.assertIsNone(e);self.assertIn('deadline',r);self.assertEqual(t.accepted,1)
 def test_revoke_blocks_all_subsequent(self):
  t=RoiAnchorTracker(image(60,90),geo(60,90),0.);t.withdraw('goal_revoke');self.assertIsNone(t.update(image(60,90),20.)[0]);self.assertTrue(t.closed)
 def test_stale_timestamp_and_gap(self):
  t=RoiAnchorTracker(image(60,90),geo(60,90),0.);self.assertIsNone(t.update(image(60,90),0.)[0]);self.assertTrue(t.closed)
  t=RoiAnchorTracker(image(60,90),geo(60,90),0.);self.assertIsNone(t.update(image(65,90),180.)[0]);self.assertTrue(t.closed)
 def test_scope_cannot_silently_widen(self):
  with self.assertRaises(ValueError):RoiAnchorTracker(image(60,90),geo(60,90),0.,IdentityLease('class_any','Any verified class candidate allowed.','Patterned target.'))
 def test_bad_rgb_fails_closed(self):
  t=RoiAnchorTracker(image(60,90),geo(60,90),0.);self.assertIsNone(t.update(np.zeros((40,40,3),np.uint8),20.)[0]);self.assertTrue(t.closed)
 def test_geometry_none_or_outside_hold(self):
  self.assertIsNone(propose(image(50,80),None)[0]);self.assertIsNone(propose(image(50,80),(-1,15))[0])
 def test_point_geometry_closed_circle(self):
  rgb=np.full((300,400,3),[30,75,110],np.uint8);cv2.circle(rgb,(192,155),26,(215,224,24),-1);cv2.circle(rgb,(192,155),15,(40,168,250),-1)
  g,r=propose(rgb,(193,156));self.assertIsNotNone(g,r);self.assertGreaterEqual(iou(g.box,(166,129,219,182)),.50)
 def test_point_geometry_blank_ambiguous(self):
  rgb=np.zeros((300,400,3),np.uint8);self.assertIsNone(propose(rgb,(170,150))[0])

def local_fault_matrix():
 names=('test_stationary_retired_same_place_cannot_reopen','test_far_new_copy_not_rebound','test_deadline_blocks_proposal','test_revoke_blocks_all_subsequent','test_stale_timestamp_and_gap','test_scope_cannot_silently_widen','test_bad_rgb_fails_closed','test_geometry_none_or_outside_hold','test_point_geometry_blank_ambiguous')
 out=[]
 for name in names:
  r=unittest.TestResult();RoiDev(name).run(r);out.append({'case':name,'blocked':r.wasSuccessful(),'actualInputSent':False,'errors':len(r.errors)+len(r.failures)})
 return out
if __name__=='__main__':cv2.setNumThreads(1);unittest.main(verbosity=2)
