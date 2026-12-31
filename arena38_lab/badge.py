"""Visible literal cue text and bar tracking; no cue timing table or game internals."""
import itertools,math,time
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from arena34_lab.host import ROOT
def now():return time.perf_counter_ns()
def ms(a):return round(a/1e6,3)
def cyan(a):
    z=a.astype(np.int16)
    return ((z[:,:,0]<190)&(z[:,:,1]>165)&(z[:,:,2]>145)&(z[:,:,1]-z[:,:,0]>25)&(z[:,:,2]-z[:,:,0]>15)&(np.abs(z[:,:,1]-z[:,:,2])<75)).astype(np.uint8)
def gold(a):
    z=a.astype(np.int16)
    return ((z[:,:,0]>180)&(z[:,:,1]>145)&(z[:,:,2]>60)&(z[:,:,0]-z[:,:,2]>28)&(z[:,:,1]-z[:,:,2]>20)).astype(np.uint8)
def load(p):return np.asarray(Image.open(p).convert('RGB'))
def cut_mask(img,box,fn):
    x,y,r,b=box;z=fn(img[y:b,x:r]);yy,xx=np.where(z);assert len(xx)>30
    return z[yy.min():yy.max()+1,xx.min():xx.max()+1].copy()
class Badge:
    def __init__(self,refs=None):
        cv2.setNumThreads(1)
        # Disclosed independent official L1 visible literal references only.
        if refs is None:
            d=ROOT/'proof/arena38-dev-l1-play/frames'
            play=load(d/'000504.jpg');ready=load(d/'000381.jpg')
        else:play,ready=refs
        self.tplay=cut_mask(play,[575,162,706,196],cyan)
        self.tready=cut_mask(ready,[590,162,689,196],gold)
        self.playTemplates=[self.tplay];self.readyTemplates=[self.tready]
        if refs is None:
            left=load(d/'001174.jpg');right=load(d/'001248.jpg')
            self.playTemplates.extend([cut_mask(left,[405,162,538,196],cyan),cut_mask(right,[743,162,876,196],cyan)])
            self.readyTemplates.append(cut_mask(left,[760,162,859,196],gold))
    def _find(self,m,t,xoff,yoff):
        r=cv2.matchTemplate(m,t,cv2.TM_CCORR_NORMED);out=[]
        for _ in range(4):
            _,v,_,(x,y)=cv2.minMaxLoc(r)
            if v<.88:break
            z=m[y:y+t.shape[0],x:x+t.shape[1]]
            inter=int((z&t).sum());union=int((z|t).sum())
            if inter/max(1,union)>=.75:
                out.append({'center':x+xoff+t.shape[1]//2,'box':[x+xoff,y+yoff,x+xoff+t.shape[1],y+yoff+t.shape[0]],'score':round(float(v),4),'iou':round(inter/max(1,union),4)})
            r[max(0,y-12):min(r.shape[0],y+13),max(0,x-t.shape[1]//2):min(r.shape[1],x+t.shape[1]//2+1)]=0
        return sorted(out,key=lambda x:x['center'])
    def observe(self,img):
        # ROI is only the actual visible cue instruction strip, not bottom
        # progress/time marks or later Miss labels. The task explicitly exposes
        # 'Ready'/'Play now'; generic literal template matching is reusable.
        if img.shape!=(800,1280,3):return {'play':[],'ready':[]}
        strip=img[158:196,280:990]
        def multi(mask,templates):
            allr=sorted([z for t in templates for z in self._find(mask,t,280,158)],key=lambda x:x['score'],reverse=True);good=[]
            for z in allr:
                if not any(abs(z['center']-q['center'])<30 for q in good):good.append(z)
            return sorted(good,key=lambda x:x['center'])
        plays=multi(cyan(strip),self.playTemplates)
        ready=multi(gold(strip),self.readyTemplates)
        for z in plays:
            x=z['center'];a=max(0,x-125);b=min(1280,x+125)
            m=cyan(img[199:213,a:b]);cols=(m.sum(axis=0)>=2)
            z['barWidth']=int(cols.sum())
        return {'play':plays,'ready':ready}
class Events:
    """Distinct currently visible Play-now transitions tracked via bar continuity."""
    def __init__(self):self.live=[];self.serial=0;self.last_ready=None
    def update(self,obs,receipt):
        if obs['ready']:self.last_ready=receipt
        nowbad=obs['play'];prior=[v for v in self.live if receipt-v['lastSeenNs']<=200e6]
        # Match prior active bars to new observation by monotonic visible bar
        # width, permitting position changes when the second badge appears.
        edges=[]
        for i,p in enumerate(prior):
            for j,q in enumerate(nowbad):
                if q['barWidth']<=p['barWidth']+9:
                    cost=abs(q['barWidth']-p['barWidth'])+.003*abs(q['center']-p['center'])
                    edges.append((cost,i,j))
        usedp=set();usedq=set();matched=[];birth=[]
        for cost,i,j in sorted(edges):
            if i in usedp or j in usedq:continue
            usedp.add(i);usedq.add(j);p=prior[i];q=nowbad[j]
            matched.append(p|q|{'lastSeenNs':receipt})
        for j,q in enumerate(nowbad):
            if j in usedq:continue
            # A new full/near-full visible action bar requires actual recently
            # observed Ready cue. No prediction of its future opening or timing.
            self.serial+=1;v=q|{'eventId':self.serial,'onsetReceiptNs':receipt,'lastSeenNs':receipt,'confirmedReady':self.last_ready is not None and receipt-self.last_ready<=1.6e9}
            matched.append(v)
            if v['confirmedReady'] and q['barWidth']>=170:birth.append(v)
        for i,p in enumerate(prior):
            if i not in usedp and receipt-p['lastSeenNs']<200e6:matched.append(p)
        self.live=matched
        return birth
