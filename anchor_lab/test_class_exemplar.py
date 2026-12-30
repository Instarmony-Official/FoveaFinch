"""Pre-admission tests for a generic positive/forbidden visual class matcher."""
import cv2,numpy as np,time,unittest
from .class_exemplar import ExemplarMatcher

def frame(targets,base=(40,90,70)):
    im=np.full((675,960,3),base,np.uint8);im[:100]=10;im[632:]=10
    for x,y,kind in targets:
        cv2.ellipse(im,(x,y),(26,35),0,0,360,(188,155,119),-1);cv2.circle(im,(x,y+4),14,(233,204,158),-1)
        if kind=='negative':cv2.rectangle(im,(x-24,y-43),(x+24,y-29),(225,25,85),-1)
    return im

def matcher():return ExemplarMatcher(frame([(340,300,'positive')]),(340,304),frame([(530,340,'negative')]),(530,344))
class ClassDev(unittest.TestCase):
    def test_explicit_positive_and_negative(self):
        m=matcher();self.assertTrue(m.ready,m.setup_summary());im=frame([(230,340,'negative'),(580,400,'positive')]);a,r=m.locate(im);self.assertEqual(len(a),1);self.assertLess(abs(a[0]['point'][0]-580),3);self.assertIsNotNone(m.new_instance(im,a[0],0.))
    def test_all_fresh_distinct_instances(self):
        m=matcher();im=frame([(230,340,'positive'),(580,400,'positive')]);a,r=m.locate(im);self.assertEqual(len(a),2)
        trackers=[m.new_instance(im,r,0.) for r in a];self.assertTrue(all(t is not None for t in trackers));trackers[0].withdraw('completed_current_instance');self.assertIsNone(trackers[0].update(im,20.)[0]);self.assertIsNotNone(trackers[1].update(im,20.)[0])
    def test_class_faults(self):
        for r in faults():self.assertTrue(r['blocked'],r)

def faults():
    m=matcher();rows=[]
    def add(case,fn):
        try:fn();ok=True
        except Exception:ok=False
        rows.append({'case':case,'blocked':ok,'actualInputSent':False})
    for i,(x,y) in enumerate(((170,230),(300,270),(410,400),(620,440),(780,280),(850,510),(320,490),(700,200))):
        def fn(x=x,y=y):assert not m.locate(frame([(x,y,'negative')]))[0]
        add('forbidden_visual_instance_'+str(i),fn)
        def no(x=x,y=y):assert not m.locate(frame([],base=(40+x%6,90+y%7,70)))[0]
        add('no_current_foreground_'+str(i),no)
        def outside(x=x,y=y):assert not m.locate(frame([(x,25,'positive')]))[0]
        add('outside_arena_'+str(i),outside)
        def deadline(x=x,y=y):assert not m.locate(frame([(x,y,'positive')]),deadline_ns=time.perf_counter_ns()-1)[0]
        add('expired_'+str(i),deadline)
    def invalid():assert not ExemplarMatcher(frame([]),(340,304),frame([]),(530,344)).ready
    def no_class_distinction():assert not ExemplarMatcher(frame([(340,300,'positive')]),(340,304),frame([(340,300,'positive')]),(340,304)).ready
    add('invalid_reference_geometry',invalid);add('no_positive_negative_contrast',no_class_distinction)
    return rows
if __name__=='__main__':cv2.setNumThreads(1);unittest.main(verbosity=2)
