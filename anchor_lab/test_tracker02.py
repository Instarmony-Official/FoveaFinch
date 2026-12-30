"""Synthetic development only: clipped geometry, unique jumps, false replacements."""
import unittest,math,time
import cv2
import numpy as np
from .tracker import center
from .tracker02 import PartialAnchorTracker,intersection,box_iou

rng=np.random.default_rng(19001)
H,W=360,480
BG=rng.integers(12,55,size=(H,W,3),dtype=np.uint8)
PATCH=rng.integers(75,256,size=(36,44,3),dtype=np.uint8)
cv2.rectangle(PATCH,(2,2),(41,33),(245,230,30),2)
cv2.circle(PATCH,(20,18),8,(10,255,240),-1)

def image(x=None,y=None,distractor=None):
    f=BG.copy()
    def add(u,v):
        h,w=PATCH.shape[:2];x1,y1=max(0,u),max(0,v);x2,y2=min(W,u+w),min(H,v+h)
        if x1<x2 and y1<y2:f[y1:y2,x1:x2]=PATCH[y1-v:y2-v,x1-u:x2-u]
    if x is not None:add(x,y)
    if distractor is not None:add(*distractor)
    return f

def box(x,y):return (float(x),float(y),float(x+44),float(y+36))
def visible_box(x,y):
    a=intersection(box(x,y),(H,W,3))
    return None if a is None else tuple(float(q) for q in a[1])

class Tracker02Dev(unittest.TestCase):
    def test_full_texture_translation(self):
        t=PartialAnchorTracker(image(65,90),box(65,90),0.)
        for i in range(1,7):
            x,y=65+13*i,90+4*i
            e,r=t.update(image(x,y),i*200.)
            self.assertIsNotNone(e,r);self.assertGreaterEqual(box_iou(e.box,box(x,y)),.68)
    def test_right_partial_clipped_then_exit(self):
        t=PartialAnchorTracker(image(390,120),box(390,120),0.)
        for i,x in enumerate((405,420,435,450,462),1):
            e,r=t.update(image(x,120),i*200.)
            self.assertIsNotNone(e,(x,r));self.assertGreaterEqual(box_iou(e.box,visible_box(x,120)),.5,(x,e.box))
        self.assertIsNone(t.update(image(490,120),1200.)[0])
    def test_left_partial_clipped(self):
        t=PartialAnchorTracker(image(70,100),box(70,100),0.)
        for i,x in enumerate((52,34,16,-2,-14,-23),1):
            e,r=t.update(image(x,100),i*180.)
            self.assertIsNotNone(e,(x,r));self.assertGreaterEqual(box_iou(e.box,visible_box(x,100)),.5)
    def test_top_partial_clipped(self):
        t=PartialAnchorTracker(image(180,55),box(180,55),0.)
        for i,y in enumerate((40,25,10,-4,-15),1):
            e,r=t.update(image(180,y),i*175.)
            self.assertIsNotNone(e,(y,r));self.assertGreaterEqual(box_iou(e.box,visible_box(180,y)),.5)
    def test_corner_clipping_visible_fraction(self):
        t=PartialAnchorTracker(image(55,48),box(55,48),0.)
        for i,(x,y) in enumerate(((36,31),(17,15),(-2,-2),(-10,-9)),1):
            e,r=t.update(image(x,y),i*180.)
            self.assertIsNotNone(e,((x,y),r));self.assertGreaterEqual(box_iou(e.box,visible_box(x,y)),.5)
        self.assertIsNone(t.update(image(-50,-45),900.)[0])

    def test_partial_then_full_exit_identical_distractor(self):
        t=PartialAnchorTracker(image(405,120),box(405,120),0.)
        self.assertIsNotNone(t.update(image(425,120),200.)[0])
        self.assertIsNotNone(t.update(image(445,120),400.)[0])
        self.assertIsNotNone(t.update(image(460,120),600.)[0])
        e,r=t.update(image(490,120,distractor=(320,120)),800.)
        self.assertIsNone(e,r)
        self.assertIsNone(t.update(image(510,120,distractor=(328,120)),1000.)[0])
    def test_fully_exited_near_identical_replacement(self):
        # Same appearance car enters close to the just-exited tracked car,
        # not a license to silently substitute a new identity.
        t=PartialAnchorTracker(image(390,120),box(390,120),0.)
        for i,x in enumerate((410,430,450,462),1):
            self.assertIsNotNone(t.update(image(x,120),i*200.)[0])
        e,r=t.update(image(490,120,distractor=(425,120)),1000.)
        self.assertIsNone(e,r)

    def test_unique_large_jump_needs_two_observations_then_reacquires(self):
        t=PartialAnchorTracker(image(60,110),box(60,110),0.)
        self.assertTrue(t.initially_unique)
        first,r=t.update(image(230,110),200.)
        self.assertIsNone(first,r)
        second,r=t.update(image(320,120),400.)
        self.assertIsNotNone(second,r)
        self.assertGreaterEqual(box_iou(second.box,box(320,120)),.65)
        self.assertTrue(second.broader_reacquisition)
    def test_same_looks_disable_broad_replacement(self):
        t=PartialAnchorTracker(image(60,110,distractor=(250,120)),box(60,110),0.)
        self.assertFalse(t.initially_unique)
        for i in (1,2):
            e,r=t.update(image(distractor=(250+10*i,120)),i*200.)
            self.assertIsNone(e,r)
    def test_withdraw_never_reacquires(self):
        t=PartialAnchorTracker(image(60,110),box(60,110),0.)
        t.withdraw("revoked")
        self.assertIsNone(t.update(image(230,120),200.)[0])
    def test_absence_no_false_candidate(self):
        t=PartialAnchorTracker(image(60,110),box(60,110),0.)
        self.assertIsNotNone(t.update(image(75,112),200.)[0])
        self.assertIsNone(t.update(image(),400.)[0])
        self.assertIsNone(t.update(image(),600.)[0])
    def test_small_fragment_below_min_fraction_not_accepted(self):
        t=PartialAnchorTracker(image(410,100),box(410,100),0.)
        for i,x in enumerate((425,445,461),1):
            self.assertIsNotNone(t.update(image(x,100),200.*i)[0])
        e,r=t.update(image(474,100),800.)
        self.assertIsNone(e,r)
if __name__=="__main__":
    cv2.setNumThreads(1)
    unittest.main(verbosity=2)
