"""Generic short-horizon RGB anchor tracker; no game source, input API or data labels.

Only current pixels, initial visible rectangle and previous internal estimates.
The supplied target bbox is an oracle diagnostic anchor, not an AI grounding.
"""
from dataclasses import dataclass
import math
import cv2
import numpy as np

@dataclass(frozen=True)
class Params:
    search_radius_px:float=150.
    maximum_search_radius_px:float=235.
    min_appearance:float=.72
    min_original_appearance:float=.62
    update_appearance:float=.88
    distinct_margin:float=.075
    flow_bonus:float=.10
    position_penalty:float=.11
    max_anchor_age_ms:float=2800.
    max_observation_gap_ms:float=700.
    max_reacquisition_gap_ms:float=1050.
    min_reacquire_appearance:float=.79
    scales:tuple=(.9,1.,1.10)
    adaptation_alpha:float=.10

PARAMS=Params()

@dataclass(frozen=True)
class Estimate:
    box:tuple
    confidence:float
    source:str
    appearance:float
    alternative_score:float|None
    flow_points:int

def center(b):return np.array([(b[0]+b[2])/2.,(b[1]+b[3])/2.],dtype=np.float32)
def wh(b):return float(b[2]-b[0]),float(b[3]-b[1])
def make_box(x,y,w,h):return (float(x),float(y),float(x+w),float(y+h))
def valid_box(b,shape):
    if not isinstance(b,(list,tuple)) or len(b)!=4:return False
    if any(type(x) not in (int,float) or not math.isfinite(x) for x in b):return False
    h,w=shape[:2]
    return 0<=b[0]<b[2]<=w and 0<=b[1]<b[3]<=h and b[2]-b[0]>=3 and b[3]-b[1]>=3

def pixels(image,b):
    x1,y1,x2,y2=map(int,map(round,b))
    if x2<=x1 or y2<=y1:return None
    return image[y1:y2,x1:x2]

def same_size(a,b):
    return cv2.resize(a,(b.shape[1],b.shape[0]),interpolation=cv2.INTER_LINEAR) if a.shape[:2]!=b.shape[:2] else a

def appearance(template,patch):
    if patch is None or patch.size==0:return 0.
    p=same_size(patch,template)
    # Normalized shape similarity plus color consistency. Flat templates use
    # photometric agreement rather than undefined mean-centered correlation.
    mae=float(np.mean(cv2.absdiff(template,p)))/255.
    if float(np.mean(np.std(template,axis=(0,1))))<5.:
        return max(0.,1.-2.5*mae)
    raw=float(cv2.matchTemplate(p,template,cv2.TM_CCOEFF_NORMED)[0,0])
    if not math.isfinite(raw):return 0.
    return max(0.,min(1.,raw-.28*mae))

class AnchorTracker:
    def __init__(self,rgb,bbox,observation_ms,params=PARAMS):
        if rgb.ndim!=3 or rgb.shape[2]!=3 or rgb.dtype!=np.uint8 or not valid_box(bbox,rgb.shape):
            raise ValueError("Invalid observed RGB/anchor")
        self.p=params
        self.shape=rgb.shape
        self.bbox=tuple(float(x) for x in bbox)
        self.original=pixels(rgb,self.bbox).copy()
        self.template=self.original.copy()
        self.gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
        self.ts=float(observation_ms);self.first_ts=self.ts;self.last_seen_ts=self.ts
        self.vel=np.zeros(2,dtype=np.float32)
        self.lost=0;self.pending=None
        self.reason="oracle_anchor_initialized"
        self.closed=False

    def withdraw(self,reason):
        self.closed=True;self.reason=reason
        self.pending=None

    def flow(self,gray,radius):
        """Forward/backward consistent KLT points from last trusted visual bbox."""
        x1,y1,x2,y2=map(int,map(round,self.bbox))
        mask=np.zeros(self.gray.shape,dtype=np.uint8);mask[y1:y2,x1:x2]=255
        pts=cv2.goodFeaturesToTrack(self.gray,mask=mask,maxCorners=48,qualityLevel=.012,minDistance=3,blockSize=3)
        if pts is None or len(pts)<3:return None,0,False
        moved,status,_=cv2.calcOpticalFlowPyrLK(self.gray,gray,pts,None,winSize=(21,21),maxLevel=3,
            criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,24,.03))
        if moved is None or status is None:return None,0,False
        back,ret,_=cv2.calcOpticalFlowPyrLK(gray,self.gray,moved,None,winSize=(21,21),maxLevel=3,
            criteria=(cv2.TERM_CRITERIA_EPS|cv2.TERM_CRITERIA_COUNT,24,.03))
        if back is None or ret is None:return None,0,False
        a=pts.reshape(-1,2);b=moved.reshape(-1,2);c=back.reshape(-1,2)
        ok=(status.reshape(-1)>0)&(ret.reshape(-1)>0)&(np.linalg.norm(a-c,axis=1)<2.)&np.isfinite(b).all(1)
        d=b[ok]-a[ok]
        if len(d)<3 or len(d)/len(a)<.35:return None,len(d),False
        med=np.median(d,axis=0);err=np.linalg.norm(d-med,axis=1)
        inliers=d[err<=max(2.5,.14*min(wh(self.bbox)))]
        if len(inliers)<3 or len(inliers)/len(a)<.32:return None,len(inliers),False
        med=np.median(inliers,axis=0)
        if np.linalg.norm(med)>radius:return None,len(inliers),False
        r=tuple(float(x) for x in (np.array(self.bbox)+np.tile(med,2)))
        if not valid_box(r,self.shape):return None,len(inliers),False
        reliable=len(inliers)>=5 and len(inliers)/len(a)>=.55
        return r,len(inliers),reliable

    def templates(self,rgb,pred,radius):
        """Bounded normalized multi-scale search; return distinct raw peaks."""
        w0,h0=wh(self.bbox);H,W=rgb.shape[:2]
        x1=max(0,int(math.floor(pred[0]-radius-w0*.75)))
        y1=max(0,int(math.floor(pred[1]-radius-h0*.75)))
        x2=min(W,int(math.ceil(pred[0]+radius+w0*.75)))
        y2=min(H,int(math.ceil(pred[1]+radius+h0*.75)))
        search=rgb[y1:y2,x1:x2]
        rows=[]
        if search.size==0:return rows
        for sc in self.p.scales:
            w,h=max(3,int(round(w0*sc))),max(3,int(round(h0*sc)))
            if w>search.shape[1] or h>search.shape[0]:continue
            temp=cv2.resize(self.template,(w,h),interpolation=cv2.INTER_LINEAR)
            flat=float(np.mean(np.std(temp,axis=(0,1))))<5.
            method=cv2.TM_SQDIFF_NORMED if flat else cv2.TM_CCOEFF_NORMED
            response=cv2.matchTemplate(search,temp,method)
            if flat:response=1.-response
            np.nan_to_num(response,copy=False,nan=-2.,posinf=-2.,neginf=-2.)
            # Three distinct candidates; suppress neighboring shifts of the same object.
            for _ in range(3):
                _,value,_,loc=cv2.minMaxLoc(response)
                if value<.35:break
                x,y=loc;candidate=make_box(x+x1,y+y1,w,h)
                if valid_box(candidate,rgb.shape):
                    rows.append((candidate,"template"))
                sx,sy=max(3,int(w*.65)),max(3,int(h*.65))
                response[max(0,y-sy):min(response.shape[0],y+sy+1),max(0,x-sx):min(response.shape[1],x+sx+1)]=-2.
        return rows

    def update(self,rgb,observation_ms):
        """Current RGB only. Return estimate or explicit hold reason."""
        if self.closed:return None,self.reason
        if rgb.shape!=self.shape or rgb.dtype!=np.uint8:
            self.withdraw("bad_rgb_shape");return None,self.reason
        if not isinstance(observation_ms,(float,int)) or not math.isfinite(observation_ms):
            self.withdraw("bad_observation_time");return None,self.reason
        ts=float(observation_ms);dt=ts-self.ts
        if dt<=0 or dt>self.p.max_observation_gap_ms or ts-self.first_ts>self.p.max_anchor_age_ms:
            self.withdraw("observation_gap_or_anchor_age");return None,self.reason
        gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
        elapsed=ts-self.last_seen_ts
        if elapsed>self.p.max_reacquisition_gap_ms:
            self.withdraw("long_unverified_target_gap");return None,self.reason
        pred=center(self.bbox)+self.vel*min(500.,elapsed)
        radius=min(self.p.maximum_search_radius_px,max(self.p.search_radius_px,self.p.search_radius_px+float(np.linalg.norm(self.vel))*min(300.,elapsed)))
        flows,points,flow_reliable=self.flow(gray,radius) if self.lost==0 else (None,0,False)
        candidates=self.templates(rgb,pred,radius)
        if flows is not None:candidates.append((flows,"flow"))
        scored=[]
        for b,source in candidates:
            patch=pixels(rgb,b)
            match=appearance(self.template,patch);original=appearance(self.original,patch)
            if match<self.p.min_appearance or original<self.p.min_original_appearance:continue
            dist=float(np.linalg.norm(center(b)-pred))
            score=match-self.p.position_penalty*min(1.,dist/max(1.,radius))
            near_flow=bool(flows is not None and np.linalg.norm(center(b)-center(flows))<=max(5.,.36*min(wh(b))))
            if near_flow and flow_reliable:score+=self.p.flow_bonus
            scored.append((score,match,b,source,near_flow,original))
        self.ts=ts
        if not scored:
            self.lost+=1;self.pending=None;self.reason="no_appearance_candidate";return None,self.reason
        scored.sort(key=lambda x:x[0],reverse=True)
        best=scored[0];score,match,b,source,near_flow,original=best
        # An appearance-identical object far outside the predicted motion corridor
        # is not the same identity without reliable temporal correspondence.
        # This is deliberately conservative under an unfamiliar large jump.
        diag=math.hypot(*wh(self.bbox))
        corridor=max(34.,.85*diag+.24*radius+.35*float(np.linalg.norm(self.vel))*min(300.,elapsed))
        if np.linalg.norm(center(b)-pred)>corridor and not (near_flow and flow_reliable):
            self.lost+=1;self.pending=None;self.reason="unconfirmed_identity_jump";return None,self.reason
        # Only count a geometrically distinct alternative; duplicates at nearby scales
        # are not a second object. An unconfirmed similar alternative -> hold.
        other=next((x for x in scored[1:] if np.linalg.norm(center(x[2])-center(b))>max(7.,.52*min(wh(b)))),None)
        if other is not None and score-other[0]<self.p.distinct_margin and not (near_flow and flow_reliable and not other[4]):
            self.lost+=1;self.pending=None;self.reason="ambiguous_distinct_candidate";return None,self.reason
        if self.lost:
            # After loss, two independently observed consistent matches; no actuation
            # at the first reappearance or after a prolonged unverified gap.
            if match<self.p.min_reacquire_appearance:
                self.pending=None;self.lost+=1;self.reason="weak_reacquisition";return None,self.reason
            if self.pending is None or np.linalg.norm(center(b)-center(self.pending))>max(60.,1.45*min(wh(b))):
                self.pending=b;self.lost+=1;self.reason="reacquire_needs_second_observation";return None,self.reason
        prev=center(self.bbox);new=center(b);newvel=(new-prev)/max(1.,elapsed)
        self.vel=.60*self.vel+.40*newvel
        self.bbox=tuple(float(x) for x in b);self.last_seen_ts=ts
        self.gray=gray;self.lost=0;self.pending=None
        if match>=self.p.update_appearance and original>=self.p.update_appearance:
            patch=same_size(pixels(rgb,b),self.template)
            self.template=cv2.addWeighted(self.template,1.-self.p.adaptation_alpha,patch,self.p.adaptation_alpha,0.)
        self.reason="fresh_confident_visual_anchor"
        return Estimate(self.bbox,float(match),("both" if near_flow and flow_reliable else source),
                        float(match),float(other[0]) if other is not None else None,int(points)),self.reason

class StaticAnchor:
    """Intentionally static coordinate diagnostic, same initial anchor and guard."""
    def __init__(self,rgb,bbox,observation_ms,params=PARAMS):
        if not valid_box(bbox,rgb.shape):raise ValueError("Invalid initial anchor")
        self.bbox=tuple(float(x) for x in bbox);self.shape=rgb.shape;self.first_ts=float(observation_ms)
        self.p=params;self.ts=self.first_ts;self.closed=False;self.reason="oracle_anchor_initialized"
    def withdraw(self,reason):self.closed=True;self.reason=reason
    def update(self,rgb,observation_ms):
        if self.closed:return None,self.reason
        if rgb.shape!=self.shape or not math.isfinite(float(observation_ms)) or not 0<observation_ms-self.ts<=self.p.max_observation_gap_ms or observation_ms-self.first_ts>self.p.max_anchor_age_ms:
            self.withdraw("observation_gap_or_anchor_age");return None,self.reason
        self.ts=float(observation_ms)
        return Estimate(self.bbox,1.,"static",1.,None,0),"static_oracle_coordinate"
