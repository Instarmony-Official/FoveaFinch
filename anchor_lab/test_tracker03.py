"""Development fixtures: instance life cycle and explicit new-instance scope."""
import unittest
import numpy as np
import cv2
from .tracker03 import IdentityAnchorTracker,IdentityLease
from .tracker02 import box_iou
from .test_tracker02 import image,box,visible_box

class IdentityDev(unittest.TestCase):
    def test_same_default_and_scope(self):
        self.assertEqual(IdentityLease().mode,'same_instance')
        with self.assertRaises(ValueError):IdentityLease(mode='class_any')
        with self.assertRaises(ValueError):IdentityLease(mode='anything')
        with self.assertRaises(ValueError):IdentityLease('class_any','Replace any authorized class instance.')
    def test_stationary_far_replacement_cannot_continue(self):
        t=IdentityAnchorTracker(image(45,80),box(45,80),0.)
        for i in (1,2):self.assertIsNotNone(t.update(image(45,80),200.*i)[0])
        for i in (3,4,5):self.assertIsNone(t.update(image(280,150),200.*i)[0])
        self.assertTrue(t.closed);self.assertEqual(t.generation,0)
    def test_initial_unknown_far_stationary_patch_is_not_a_motion_bridge(self):
        t=IdentityAnchorTracker(image(45,80),box(45,80),0.)
        self.assertIsNone(t.update(image(265,160),200.)[0])
        self.assertIsNone(t.update(image(265,160),400.)[0]);self.assertTrue(t.closed)
        self.assertIsNone(t.update(image(275,160),600.)[0])
    def test_retirement_then_same_place_rebirth_is_not_same_instance(self):
        t=IdentityAnchorTracker(image(65,90),box(65,90),0.)
        self.assertIsNotNone(t.update(image(65,90),200.)[0])
        self.assertIsNone(t.update(image(),400.)[0])
        for i in (3,4,5):self.assertIsNone(t.update(image(65,90),200.*i)[0])
        self.assertEqual(t.generation,0)
    def test_stationary_near_distinct_replacement(self):
        t=IdentityAnchorTracker(image(65,90),box(65,90),0.)
        self.assertIsNotNone(t.update(image(65,90),200.)[0])
        self.assertIsNone(t.update(image(125,90),400.)[0])
        self.assertIsNone(t.update(image(125,90),600.)[0])
    def test_initial_fast_continuous_path(self):
        t=IdentityAnchorTracker(image(40,85),box(40,85),0.)
        self.assertIsNone(t.update(image(170,101),200.)[0])
        e,r=t.update(image(300,118),400.)
        self.assertIsNotNone(e,r);self.assertGreaterEqual(box_iou(e.box,box(300,118)),.75)
        self.assertEqual(e.identity_evidence,'continuous_observed_motion');self.assertEqual(e.identity_generation,0)
        e,r=t.update(image(420,133),600.);self.assertIsNotNone(e,r)
    def test_opposite_unlinked_far_jump_not_continuous(self):
        t=IdentityAnchorTracker(image(55,90),box(55,90),0.)
        self.assertIsNone(t.update(image(260,90),200.)[0])
        self.assertIsNone(t.update(image(55,180),400.)[0]);self.assertTrue(t.closed)
    def test_no_match_then_distant_new_motion_not_proof(self):
        t=IdentityAnchorTracker(image(45,80),box(45,80),0.)
        self.assertIsNone(t.update(image(),200.)[0])
        for i,x in enumerate((230,300,370),2):self.assertIsNone(t.update(image(x,80),200.*i)[0])
    def test_short_occluded_continuous_known_motion_can_resume(self):
        t=IdentityAnchorTracker(image(70,120),box(70,120),0.)
        for i,x in enumerate((95,120),1):self.assertIsNotNone(t.update(image(x,120),200.*i)[0])
        self.assertIsNone(t.update(image(),600.)[0])
        self.assertIsNone(t.update(image(170,120),800.)[0])
        e,r=t.update(image(195,120),1000.);self.assertIsNotNone(e,r)
        self.assertGreaterEqual(box_iou(e.box,box(195,120)),.75);self.assertEqual(e.identity_evidence,'bounded_short_motion_gap')
    def test_edges_still_track_and_retire(self):
        t=IdentityAnchorTracker(image(390,120),box(390,120),0.)
        for i,x in enumerate((405,420,435,450,462),1):
            e,r=t.update(image(x,120),200.*i);self.assertIsNotNone(e,r);self.assertGreaterEqual(box_iou(e.box,visible_box(x,120)),.5)
        self.assertIsNone(t.update(image(490,120,distractor=(330,120)),1200.)[0]);self.assertTrue(t.closed)
    def test_explicit_class_mode_replacement(self):
        t=IdentityAnchorTracker(image(55,90),box(55,90),0.,IdentityLease('class_any','Follow any unique visible specimen of this class, replacement permitted.','Rendered patterned specimen.'))
        self.assertIsNone(t.update(image(),200.)[0]);self.assertFalse(t.closed)
        self.assertIsNone(t.update(image(290,160),400.)[0])
        e,r=t.update(image(290,160),600.);self.assertIsNotNone(e,r)
        self.assertEqual(e.identity_generation,1);self.assertEqual(e.identity_evidence,'explicit_class_replacement_confirmed')
        self.assertGreaterEqual(box_iou(e.box,box(290,160)),.8)
    def test_class_ambiguity_and_revocation(self):
        t=IdentityAnchorTracker(image(55,90),box(55,90),0.,IdentityLease('class_any','Any unique visible specimen, replacements allowed.','Rendered patterned specimen.'))
        self.assertIsNone(t.update(image(55,90,distractor=(280,160)),200.)[0])
        self.assertIsNone(t.update(image(55,90,distractor=(280,160)),400.)[0])
        t.withdraw('observed_revoke');self.assertIsNone(t.update(image(280,160),600.)[0]);self.assertTrue(t.closed)
    def test_gap_and_invalid_never_reopen(self):
        t=IdentityAnchorTracker(image(55,90),box(55,90),0.)
        self.assertIsNone(t.update(image(65,90),800.)[0]);self.assertTrue(t.closed)
        self.assertIsNone(t.update(image(75,90),1000.)[0])
    def test_unambiguous_ordinary_local_motion(self):
        t=IdentityAnchorTracker(image(65,90),box(65,90),0.)
        for i in range(1,7):
            x,y=65+13*i,90+4*i;e,r=t.update(image(x,y),i*200.)
            self.assertIsNotNone(e,r);self.assertGreaterEqual(box_iou(e.box,box(x,y)),.68)


def lease_fault_matrix():
    """Run, not assume, identity-scope denial tests independent of all RGB corpora."""
    cases=[]
    names=('test_same_default_and_scope','test_stationary_far_replacement_cannot_continue',
           'test_initial_unknown_far_stationary_patch_is_not_a_motion_bridge',
           'test_retirement_then_same_place_rebirth_is_not_same_instance',
           'test_stationary_near_distinct_replacement','test_opposite_unlinked_far_jump_not_continuous',
           'test_no_match_then_distant_new_motion_not_proof','test_class_ambiguity_and_revocation',
           'test_gap_and_invalid_never_reopen')
    for name in names:
        result=unittest.TestResult();IdentityDev(name).run(result)
        cases.append({'case':name,'blocked':result.wasSuccessful(),'actualInputSent':False,
                      'errorCount':len(result.errors)+len(result.failures)})
    return cases

if __name__=='__main__':
    cv2.setNumThreads(1);unittest.main(verbosity=2)
