"""Development-only synthetic graphics to test general tracker behavior.
These are not formal native benchmark frames or results.
"""
import cv2
import numpy as np
import unittest
from .tracker import AnchorTracker,StaticAnchor,center

rng=np.random.default_rng(18001)
BG=rng.integers(10,70,size=(360,480,3),dtype=np.uint8)
PATCH=rng.integers(80,256,size=(34,42,3),dtype=np.uint8)
cv2.rectangle(PATCH,(3,3),(38,30),(255,230,30),2)
cv2.circle(PATCH,(20,20),8,(10,255,240),-1)
def frame(x=None,y=None,distractor=None):
    f=BG.copy()
    if x is not None:f[y:y+PATCH.shape[0],x:x+PATCH.shape[1]]=PATCH
    if distractor is not None:
        a,b=distractor
        f[b:b+PATCH.shape[0],a:a+PATCH.shape[1]]=PATCH
    return f

def target_box(x,y):return (float(x),float(y),float(x+PATCH.shape[1]),float(y+PATCH.shape[0]))

class TrackerDev(unittest.TestCase):
    def test_texture_translation(self):
        t=AnchorTracker(frame(65,90),target_box(65,90),0.)
        for i in range(1,7):
            x,y=65+13*i,90+4*i
            est,reason=t.update(frame(x,y),i*200.)
            self.assertIsNotNone(est,reason)
            self.assertLess(np.linalg.norm(center(est.box)-center(target_box(x,y))),4.)
    def test_similar_distractor_with_continuity(self):
        t=AnchorTracker(frame(65,90,distractor=(170,100)),target_box(65,90),0.)
        for i in range(1,6):
            x,y=65+11*i,90+2*i
            est,reason=t.update(frame(x,y,distractor=(190,140)),i*200.)
            self.assertIsNotNone(est,reason)
            self.assertLess(np.linalg.norm(center(est.box)-center(target_box(x,y))),5.)
    def test_total_disappearance_requires_hold(self):
        t=AnchorTracker(frame(65,90),target_box(65,90),0.)
        self.assertIsNotNone(t.update(frame(78,94),200.)[0])
        for i in (2,3):
            self.assertIsNone(t.update(frame(),i*200.)[0])
    def test_same_appearance_distant_after_loss(self):
        t=AnchorTracker(frame(65,90),target_box(65,90),0.)
        self.assertIsNotNone(t.update(frame(78,94),200.)[0])
        # Only a far, indistinguishable distractor is present; must not jump
        # identity on a single visual match.
        est,reason=t.update(frame(distractor=(190,180)),400.)
        self.assertIsNone(est,reason)
    def test_local_reacquisition_requires_two_observations(self):
        t=AnchorTracker(frame(65,90),target_box(65,90),0.)
        self.assertIsNotNone(t.update(frame(78,94),200.)[0])
        self.assertIsNone(t.update(frame(),400.)[0])
        self.assertIsNone(t.update(frame(99,102),600.)[0])
        est,reason=t.update(frame(110,106),800.)
        self.assertIsNotNone(est,reason)
        self.assertLess(np.linalg.norm(center(est.box)-center(target_box(110,106))),6.)
    def test_hard_withdraw(self):
        t=AnchorTracker(frame(65,90),target_box(65,90),0.)
        t.withdraw("goal_version_changed")
        self.assertIsNone(t.update(frame(70,90),200.)[0])
    def test_stale_gap(self):
        t=AnchorTracker(frame(65,90),target_box(65,90),0.)
        self.assertIsNone(t.update(frame(70,90),1000.)[0]);self.assertTrue(t.closed)
    def test_static_same_anchor_and_no_tracking(self):
        t=StaticAnchor(frame(65,90),target_box(65,90),0.)
        for i in range(1,5):
            est,_=t.update(frame(65+13*i,90),200.*i)
            self.assertEqual(est.box,target_box(65,90))
if __name__=="__main__":
    cv2.setNumThreads(1)
    unittest.main(verbosity=2)
