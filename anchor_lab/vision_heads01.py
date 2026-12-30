"""Shared class-agnostic raw template descriptors and small class-conditioned heads.
Only independent reference candidate labels are used to fit. No heldout labels.
"""
import math,hashlib
import cv2,numpy as np
from sklearn.linear_model import LogisticRegression

METHODS=('raw_template','raw_linear','08b_linear','2b_linear')
MIN_SCORE=.50;MARGIN=.015;C=1.;MAX_ITER=500

def raw_descriptor(crop):
    """Strong generic visual template: aligned RGB, cell HOG, spatial HSV.
    Same exact candidate crop as frozen vision features, no title-specific color
    selectors. Group normalization gives each family equal weight.
    """
    im=cv2.resize(crop,(32,32),interpolation=cv2.INTER_AREA);rgb=im.astype(np.float32).reshape(-1)/255.;rgb=rgb/max(1e-8,np.linalg.norm(rgb))
    gray=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY).astype(np.float32)/255.;dx=cv2.Sobel(gray,cv2.CV_32F,1,0,ksize=1);dy=cv2.Sobel(gray,cv2.CV_32F,0,1,ksize=1);mag=np.sqrt(dx*dx+dy*dy);orient=((np.arctan2(dy,dx)+np.pi)*8/(2*np.pi)).astype(int)%8;hog=[]
    for y in range(0,32,8):
      for x in range(0,32,8):
        a=np.bincount(orient[y:y+8,x:x+8].reshape(-1),weights=mag[y:y+8,x:x+8].reshape(-1),minlength=8).astype(np.float32);hog.append(a/max(1e-8,np.linalg.norm(a)))
    hog=np.concatenate(hog);hog/=max(1e-8,np.linalg.norm(hog));hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV);hist=[]
    for y in range(0,32,16):
      for x in range(0,32,16):
        z=hsv[y:y+16,x:x+16];h=(z[:,:,0].astype(int)//15)%12;s=np.minimum(3,z[:,:,1].astype(int)//64);v=np.minimum(3,z[:,:,2].astype(int)//64);t=np.concatenate([np.bincount(h.reshape(-1),minlength=12),np.bincount(s.reshape(-1),minlength=4),np.bincount(v.reshape(-1),minlength=4)]).astype(np.float32);hist.append(t/max(1e-8,np.linalg.norm(t)))
    hist=np.concatenate(hist);hist/=max(1e-8,np.linalg.norm(hist));q=np.concatenate((rgb,hog,hist)).astype(np.float32);return q/max(1e-8,np.linalg.norm(q))

class Head:
    def __init__(self,kind,X,y):
        self.kind=kind;self.ready=False;y=np.asarray(y,dtype=np.int64);X=np.asarray(X,dtype=np.float32);self.npos=int(y.sum());self.nneg=int(len(y)-y.sum())
        if not self.npos or not self.nneg or X.ndim!=2:return
        if kind=='raw_template':self.pos=X[y==1].copy();self.neg=X[y==0].copy()
        else:self.model=LogisticRegression(C=C,class_weight='balanced',solver='liblinear',max_iter=MAX_ITER,random_state=2401).fit(X,y)
        self.ready=True
    def score(self,X):
        X=np.asarray(X,np.float32)
        if len(X)==0:return np.empty(0,np.float32)
        if not self.ready:return np.zeros(len(X),np.float32)
        if self.kind=='raw_template':
            p=(X@self.pos.T).max(axis=1);n=(X@self.neg.T).max(axis=1);return ((p-n+2.)/4.).clip(0,1)
        return self.model.predict_proba(X)[:,1]
    def parameter_hash(self):
        if not self.ready:return None
        h=hashlib.sha256()
        for a in ([self.pos,self.neg] if self.kind=='raw_template' else [self.model.coef_,self.model.intercept_]):h.update(np.ascontiguousarray(a).tobytes())
        return h.hexdigest()

def fit_with_reference_context_calibration(kind,X,y,groups):
    X=np.asarray(X,np.float32);y=np.asarray(y,np.int64);groups=np.asarray(groups);oof=[];invalid=[]
    for ctx in sorted(set(groups)):
        tr=groups!=ctx;va=groups==ctx;fit=Head(kind,X[tr],y[tr]);
        if not fit.ready:invalid.append(ctx)
        s=fit.score(X[va]);oof.extend({'context':str(ctx),'label':int(yy),'score':float(v),'validFit':fit.ready} for yy,v in zip(y[va],s))
    allfit=Head(kind,X,y)
    ng=[r['score'] for r in oof if not r['label'] and r['validFit']];pg=[r['score'] for r in oof if r['label'] and r['validFit']]
    if invalid or not allfit.ready or not ng or not pg:threshold=1.01;reason='insufficient_disjoint_reference_context_evidence'
    else:threshold=max(MIN_SCORE,max(ng)+MARGIN);reason='zero_reference_oof_negative_plus_fixed_margin'
    meta={'kind':kind,'referenceCandidateCount':len(y),'positiveCandidates':int(y.sum()),'negativeCandidates':int(len(y)-y.sum()),'contexts':sorted(set(str(g) for g in groups)),'insufficientContextFolds':invalid,'negativeOofMax':max(ng) if ng else None,'positiveOofMax':max(pg) if pg else None,'threshold':float(threshold),'thresholdRule':reason,'referenceOOFPositiveAccepted':sum(v>=threshold for v in pg),'referenceOOFPositiveCount':len(pg),'referenceOOFNegativeAccepted':sum(v>=threshold for v in ng),'referenceOOFNegativeCount':len(ng),'featureDimension':int(X.shape[1]) if X.ndim==2 else None,'headParameterSha256':allfit.parameter_hash(),'OofRows':oof,'actualReferenceOnly':True}
    return allfit,float(threshold),meta

def permit_score(s,t):return type(s) in (int,float,np.float32,np.float64) and math.isfinite(s) and 0<=s<=1 and type(t) in (int,float,np.float32,np.float64) and math.isfinite(t) and .5<=t<=1 and s>=t
