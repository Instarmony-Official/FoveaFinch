"""Class-blind low-cost discovery trigger and bounded actual current ROI proposals.
Never uses title, rule keywords, DOM, hidden state or task-specific locations.
"""
from dataclasses import dataclass,asdict,replace
import cv2,numpy as np,math,time
from .vision_candidates01 import PP,ARENA,region_proposals,area,center
from .geometry05 import iou
@dataclass(frozen=True)
class EventParams:
    coarse_div:int=4
    residual_motion:int=17
    min_motion_px:int=3
    max_regions:int=4
    max_candidate_count:int=8
    per_region:int=2
    local_min_pad:int=13
    local_max_pad:int=48
    max_local_side:int=220
    ignore_padding_px:int=10
    event_prior_ms:float=65.
    job_min_gap_ms:float=45.
    global_interval_ms:float=350.
    max_unverified_source_age_ms:float=100.
    max_replay_observation_gap_ms:float=55.
    source_history_max_frames:int=24
    min_full_visible_fraction:float=.98
    min_current_foreground_vote:float=.60
    completeness_edge_px:int=3
    current_context_rmse_max:float=36.
    current_context_side:int=32
    max_active_tracks:int=8
EP=EventParams();LOCAL=replace(PP,max_candidates=3,scale_quota=(1,1,1))

def coarse(rgb):
    a,b,c,d=ARENA;return cv2.resize(rgb[b:d,a:c],((c-a)//EP.coarse_div,(d-b)//EP.coarse_div),interpolation=cv2.INTER_AREA)

def region_box(x,y,w,h,shape,p=EP):
    a,b,c,d=ARENA;hh,ww=shape[:2];sx=(c-a)/ww;sy=(d-b)/hh;l=a+x*sx;t=b+y*sy;r=a+(x+w)*sx;bt=b+(y+h)*sy;sz=max(r-l,bt-t);pad=max(p.local_min_pad,min(p.local_max_pad,int(round(sz*.55))));cx=(l+r)/2;cy=(t+bt)/2;ww=min(p.max_local_side,r-l+2*pad);hh=min(p.max_local_side,bt-t+2*pad)
    return [max(a,int(round(cx-ww/2))),max(b,int(round(cy-hh/2))),min(c,int(round(cx+ww/2))),min(d,int(round(cy+hh/2)))]

def motion_regions(rgb,prior,ignored=(),params=EP):
    """Real downsampled pair; robust common RGB shift. No cached current RGB.
    Previously maintained identity regions are ignored *only* for event trigger.
    """
    im=coarse(rgb);old=coarse(prior);d=im.astype(np.int16)-old.astype(np.int16);shift=np.median(d[::5,::5].reshape(-1,3),axis=0).astype(np.int16);res=np.max(np.abs(d-shift),axis=2);m=(res>=params.residual_motion).astype(np.uint8);m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));a,b,c,bt=ARENA;sy=m.shape[0]/(bt-b);sx=m.shape[1]/(c-a)
    for z in ignored:
        x,y,r,d0=z;p=params.ignore_padding_px;xx=max(0,int((x-p-a)*sx));yy=max(0,int((y-p-b)*sy));rr=min(m.shape[1],int(np.ceil((r+p-a)*sx)));bb=min(m.shape[0],int(np.ceil((d0+p-b)*sy)));m[yy:bb,xx:rr]=0
    n,l,stats,_=cv2.connectedComponentsWithStats(m,8);rows=[]
    for j in range(1,n):
        x,y,w,h,k=map(int,stats[j]);
        if k<params.min_motion_px or max(w,h)>max(m.shape)*.72:continue
        box=region_box(x,y,w,h,m.shape,params);score=float(min(1.,k/90)+.3*min(1.,k/max(1,w*h)));rows.append({'box':box,'score':round(score,6),'source':'actual_changed_coarse_region','pixels':k})
    rows.sort(key=lambda q:(-q['score'],q['box']));out=[]
    for q in rows:
        if any(iou(q['box'],r['box'])>.20 for r in out):continue
        out.append(q)
        if len(out)>=params.max_regions:break
    return out,{'coarseResidualFraction':round(float(m.mean()),6),'coarseShape':list(m.shape),'commonRgbShift':shift.tolist(),'triggerCount':len(out)}

def initial_regions(rgb,params=EP):
    """Cheap current coarse scene discovery, not synchronous full native sweep.
    All hue bands, neutral bands and intensity contours are considered equally.
    """
    im=coarse(rgb);g=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY);e=cv2.Canny(g,22,68);e=cv2.morphologyEx(e,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));h,w=im.shape[:2];hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV);hue,sat,val=(hsv[:,:,k] for k in range(3));masks=[((hue//15)==k)&(sat>=45)&(val>=40) for k in range(12)];masks.extend([(sat<50)&(val>=205),(sat<50)&(val>=95)&(val<205),(val<55)]);rows=[]
    def add(x,y,ww,hh,fill,kind):
        if min(ww,hh)<2 or max(ww,hh)>52 or ww*hh<5 or max(ww/hh,hh/ww)>5:return
        box=region_box(x,y,ww,hh,im.shape);extent=min(1.,np.sqrt(ww*hh)/12);score=.66*min(1.,fill)+.34*extent;rows.append({'box':box,'score':round(float(score),6),'source':kind,'scale':0 if max(ww,hh)<7 else 1 if max(ww,hh)<17 else 2})
    contours,_=cv2.findContours(e,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    for q in contours:
        x,y,ww,hh=cv2.boundingRect(q);add(x,y,ww,hh,cv2.contourArea(q)/max(1,ww*hh),'coarse_current_contour')
    for m in masks:
        a=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));n,l,st,_=cv2.connectedComponentsWithStats(a,8)
        for i in range(1,n):
            x,y,ww,hh,k=map(int,st[i]);add(x,y,ww,hh,k/max(1,ww*hh),'coarse_current_color')
    rows.sort(key=lambda q:(-q['score'],q['box']));out=[]
    # Preserve genuinely tiny current regions in a mixed scale global probe.
    for k in (2,1,0):
        q=next((q for q in rows if q['scale']==k and all(iou(q['box'],r['box'])<.22 for r in out)),None)
        if q:out.append(q)
    for q in rows:
        if len(out)>=params.max_regions:break
        if all(q is not r and iou(q['box'],r['box'])<.22 for r in out):out.append(q)
    return out

def local_event_proposals(rgb,prior,regions,mode,params=EP):
    if mode=='global':regions=initial_regions(rgb,params)
    out=[];details=[]
    for z in regions[:params.max_regions]:
        a,b,c,d=z['box']
        if c-a<8 or d-b<8:continue
        p,meta=region_proposals(rgb,prior,params=LOCAL,arena=(a,b,c,d));details.append({'region':z,'localMeta':meta})
        for q in p[:params.per_region]:
            q=q.copy();q['eventRegion']=z['box'];x,y,r,bt=q['box'];q['candidateTouchesLocalRegionBoundary']=bool(x<=a+1 or y<=b+1 or r>=c-1 or bt>=d-1);out.append(q)
    out.sort(key=lambda z:(-z['proposalScore'],z['box']));unique=[]
    for q in out:
        if any(iou(q['box'],r['box'])>=.52 for r in unique):continue
        q['candidateId']=len(unique);unique.append(q)
        if len(unique)>=params.max_candidate_count:break
    return unique,{'mode':mode,'regions':regions,'actualLocalRefinements':details,'selected':len(unique)}
