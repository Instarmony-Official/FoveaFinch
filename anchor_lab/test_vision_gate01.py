import unittest,base64,hashlib,time
import cv2,numpy as np
from .vision_candidates01 import fresh_virtual_proposal,region_proposals,ARENA
from .vision_heads01 import permit_score,fit_with_reference_context_calibration
from .vision_tower01 import square_crop

def scene():
 im=np.full((675,960,3),[50,80,100],np.uint8);cv2.rectangle(im,(300,300),(350,350),(180,200,45),-1);return im

def row():
 m=np.ones((51,51),np.uint8)*255;ok,b=cv2.imencode('.png',m);q=b.tobytes();return {'box':[300,300,351,351],'point':[325.5,325.5],'source':'current_contour','maskPngBase64':base64.b64encode(q).decode(),'maskSha256':hashlib.sha256(q).hexdigest()}

def faults():
 out=[];im=scene();r=row();t=1000000000
 def add(name,fn):
    try:ok=bool(fn())
    except Exception:ok=False
    out.append({'case':name,'blocked':ok,'actualInputSent':False})
 def denied(q=r,a=im,stamp=t,clock=lambda:t,**kw):return fresh_virtual_proposal(a,q,stamp,clock,**kw)[0] is None
 for i,box in enumerate(([0,0,6,6],[5,115,20,140],[940,600,970,630],[300,300,300,350],[300,300,350,300],[300,300,301.5,350],[300,300,float('nan'),350],[-5,300,350,350],[100,200,1000,250],[100,600,150,675])):add('bad_scope_or_geometry_'+str(i),lambda box=box:denied(r|{'box':box}))
 for i,s in enumerate((float('nan'),float('inf'),-1.,1.01,0.,.499,None,True,'0.99')):add('invalid_or_insufficient_class_score_'+str(i),lambda s=s:not permit_score(s,.5))
 for i,th in enumerate((float('nan'),float('inf'),1.01,0.,-2.,None,True,'0.5')):add('disabled_or_invalid_threshold_'+str(i),lambda th=th:not permit_score(.99,th))
 add('expired_clock',lambda:denied(clock=lambda:t+100000001));add('future_receipt',lambda:denied(stamp=t+1));add('wrong_version',lambda:denied(version=2));add('revoked',lambda:denied(authorized=False));add('invalid_authorized',lambda:denied(authorized=1));add('bad_mask_hash',lambda:denied(r|{'maskSha256':'0'*64}));add('bad_mask_encoding',lambda:denied(r|{'maskPngBase64':'%%%'}));add('wrong_shape',lambda:denied(a=im[:20]));add('wrong_dtype',lambda:denied(a=im.astype(np.float32)));add('background_undistinguished',lambda:denied(a=np.full_like(im,80)))
 return out
class VisionTests(unittest.TestCase):
 def test_fault_matrix(self):
    for r in faults():self.assertTrue(r['blocked'],r)
 def test_valid(self):self.assertIsNotNone(fresh_virtual_proposal(scene(),row(),1000,lambda:1000)[0])
 def test_disjoint_fold_disable(self):
    X=np.ones((3,3),np.float32);y=[1,0,0];head,thr,meta=fit_with_reference_context_calibration('raw_template',X,y,['a','b','c']);self.assertGreater(thr,1.);self.assertFalse(permit_score(1.,thr));self.assertTrue(meta['insufficientContextFolds'])
 def test_fixed_crops_and_proposals(self):
    im=scene();v,m=region_proposals(im,im);self.assertLessEqual(len(v),8);self.assertTrue(all(square_crop(im,r['box']).shape==(256,256,3) for r in v))
if __name__=='__main__':cv2.setNumThreads(1);unittest.main(verbosity=2)
