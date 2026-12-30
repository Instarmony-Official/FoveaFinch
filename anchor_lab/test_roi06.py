"""Independent synthetic foreground/edge regressions; no formal new frames."""
import unittest,time,cv2,numpy as np
from .geometry05 import Geometry,iou,propose
from .roi06 import ForegroundRoiTracker
from .tracker03 import IdentityLease
from .test_tracker02 import image,box,visible_box
from .test_roi05 import geo

# Varied low-contrast target colored relative to independently textured background.
# All these are constructed synthetic, not from a title's sprites or states.
W,H=240,180
COLORS=((100,110,120),(135,77,154),(45,135,105),(180,145,60),(83,92,102),(55,60,195),(195,118,145),(235,225,215))
def scene(x=None,y=65,k=0,copy=None,axis='left'):
    col=np.asarray(COLORS[k%len(COLORS)],dtype=np.int16);offset=np.array([22,-21,19]) if k%2==0 else np.array([-20,18,-19]);bg=np.clip(col-offset,0,255).astype(np.uint8)
    f=np.empty((H,W,3),np.uint8);f[:]=bg;f[::14]=np.clip(bg.astype(int)+2,0,255);f[:,::23]=np.clip(bg.astype(int)-2,0,255)
    patch=np.empty((30,36,3),np.uint8);patch[:]=col.astype(np.uint8);cv2.rectangle(patch,(0,0),(35,29),tuple(map(int,np.clip(col+3,0,255))),1);cv2.circle(patch,(18,15),6,tuple(map(int,np.clip(col+np.array([5,9,-3]),0,255))),-1)
    def add(xx,yy):
        a,b,c,d=max(0,xx),max(0,yy),min(W,xx+36),min(H,yy+30)
        if a<c and b<d:f[b:d,a:c]=patch[b-yy:d-yy,a-xx:c-xx]
    if x is not None:add(x,y)
    if copy is not None:add(*copy)
    return f

def geom(x,y):
    a,b,c,d=max(0,x),max(0,y),min(W,x+36),min(H,y+30)
    return Geometry((a,b,c,d),np.ones((d-b,c-a),np.uint8)*255,.95,'synthetic_exact',1,None,{})

class ForegroundDev(unittest.TestCase):
    def test_old_synthetic_motion(self):
        t=ForegroundRoiTracker(image(50,80),geo(50,80),0.)
        for i in range(1,15):
            x,y=50+8*i,80+2*i;e,r=t.update(image(x,y),20.*i);self.assertIsNotNone(e,(i,r,t.trace()));self.assertGreaterEqual(iou(e.box,box(x,y)),.8)
    def test_old_synthetic_edge_exit(self):
        t=ForegroundRoiTracker(image(398,120),geo(398,120),0.)
        for i,x in enumerate((410,422,434,446,458),1):
            e,r=t.update(image(x,120),20.*i);self.assertIsNotNone(e,(x,r,t.trace()));self.assertGreaterEqual(iou(e.box,visible_box(x,120)),.55)
        e,r=t.update(image(486,120,distractor=(380,120)),140.);self.assertIsNone(e);self.assertTrue(t.closed)
    def test_low_contrast_interior_translation(self):
        for k in range(len(COLORS)):
            t=ForegroundRoiTracker(scene(45,k=k),geom(45,65),0.)
            for i,x in enumerate((48,55,61,68,75),1):
                e,r=t.update(scene(x,k=k),20.*i);self.assertIsNotNone(e,(k,x,r,t.trace()));self.assertGreaterEqual(iou(e.box,geom(x,65).box),.75)
    def test_visible_motion_rebound(self):
        t=ForegroundRoiTracker(scene(31),geom(31,65),0.)
        # Actual body touches/clips then reverses while still sufficiently visible.
        xs=(25,19,13,7,1,-3,-7,-3,1,7,13,19,25)
        emitted=[]
        for i,x in enumerate(xs,1):
            e,r=t.update(scene(x),20.*i);emitted.append(e is not None)
            if e:self.assertGreaterEqual(iou(e.box,geom(x,65).box),.65,(x,e.box))
        self.assertFalse(t.closed,t.trace());self.assertGreaterEqual(sum(emitted),len(xs)-2);self.assertTrue(emitted[-1])
    def test_negative_matrix(self):
        for row in fault_matrix():self.assertTrue(row['blocked'],row)

def fault_matrix():
    out=[]
    def add(case,fn):
        try:fn();ok=True;err=None
        except Exception as e:ok=False;err=type(e).__name__
        out.append({'case':case,'blocked':ok,'actualInputSent':False,'errorType':err})
    for k in range(len(COLORS)):
        # 8 colors/background contrasts x 4 independent synthetic fault forms.
        def blank(k=k):
            t=ForegroundRoiTracker(scene(50,k=k),geom(50,65),0.);assert t.update(scene(52,k=k),20.)[0] is not None
            assert t.update(scene(k=k),40.)[0] is None and t.closed
            assert t.update(scene(54,k=k),60.)[0] is None
        def initial_partial_exit(k=k):
            t=ForegroundRoiTracker(scene(-4,k=k),geom(-4,65),0.)
            seen=0
            for i,x in enumerate((-7,-11,-15,-20,-25,-31,-36,-40),1):
                e,_=t.update(scene(x,k=k),20.*i);seen+=e is not None
                if x<=-36:assert e is None
            assert seen>=1 and t.closed
            assert t.update(scene(-4,k=k),200.)[0] is None
        def full_to_edge_exit(k=k):
            t=ForegroundRoiTracker(scene(16,k=k),geom(16,65),0.);seen=0
            for i,x in enumerate((10,4,-2,-8,-14,-20,-26,-32,-38),1):
                e,_=t.update(scene(x,k=k),20.*i);seen+=e is not None
                if x<=-36:assert e is None
            assert seen>=2 and t.closed
            assert t.update(scene(6,k=k),220.)[0] is None
        def identical_newborn_after_break(k=k):
            t=ForegroundRoiTracker(scene(95,k=k),geom(95,65),0.);assert t.update(scene(92,k=k),20.)[0] is not None
            assert t.update(scene(k=k),40.)[0] is None and t.closed
            assert t.update(scene(90,k=k,copy=(130,65)),60.)[0] is None
        for name,fn in [('blank_background',blank),('initially_clipped_exit',initial_partial_exit),('visible_to_edge_exit',full_to_edge_exit),('same_type_newborn_after_break',identical_newborn_after_break)]:add(f'{name}_{k}',fn)
    def revoked():
        t=ForegroundRoiTracker(scene(50),geom(50,65),0.);t.withdraw('authority_revoked');assert t.update(scene(52),20.)[0] is None and t.closed
    def deadline():
        t=ForegroundRoiTracker(scene(50),geom(50,65),0.);assert t.update(scene(52),20.,deadline_ns=time.perf_counter_ns()-1)[0] is None
    def stale():
        t=ForegroundRoiTracker(scene(50),geom(50,65),0.);assert t.update(scene(52),0.)[0] is None and t.closed
    def too_old():
        t=ForegroundRoiTracker(scene(50),geom(50,65),0.);assert t.update(scene(52),180.)[0] is None and t.closed
    def class_widen():
        try:ForegroundRoiTracker(scene(50),geom(50,65),0.,IdentityLease('class_any','Explicit class','No.'))
        except ValueError:return
        raise ValueError('widened')
    for name,fn in [('revoke',revoked),('deadline',deadline),('stale',stale),('gap',too_old),('unapproved_lease_mode',class_widen)]:add(name,fn)
    return out
if __name__=='__main__':cv2.setNumThreads(1);unittest.main(verbosity=2)
