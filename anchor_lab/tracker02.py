"""Generic partially visible anchor + conservative unique-object recovery.

No title, color category, labels, game state, external input or frame preknowledge.
The visible candidate is clipped in bounds; internal full geometry is for identity
and motion only. Broader reacquisition is two observations, only when the original
anchor had independently unique pixel appearance and no later similar ambiguity.
"""
from dataclasses import dataclass
import math
import cv2
import numpy as np

from .tracker import (Params,PARAMS,Estimate,AnchorTracker,appearance,center,wh,make_box,
                      valid_box,pixels,same_size)

@dataclass(frozen=True)
class PartialParams:
    base:Params=PARAMS
    visible_fraction_min:float=.35
    partial_appearance_min:float=.81
    partial_original_min:float=.73
    partial_texture_min:float=4.
    partial_motion_extra_px:float=17.
    edge_search_px:float=64.
    crop_grid_steps:int=10
    broad_match_min:float=.90
    broad_original_min:float=.86
    broad_competitor_margin:float=.11
    similar_mark_min:float=.83
    broad_max_step_px:float=340.
    broad_refine_px:int=10
    broad_downsample:float=.5

P2=PartialParams()

@dataclass(frozen=True)
class PartialEstimate(Estimate):
    full_box:tuple=()
    visible_fraction:float=1.
    initially_unique:bool=False
    broader_reacquisition:bool=False

def intersection(b,shape):
    H,W=shape[:2]
    x1,y1,x2,y2=map(lambda x:int(round(x)),b)
    if x2-x1<3 or y2-y1<3:return None
    visible=(max(0,x1),max(0,y1),min(W,x2),min(H,y2))
    if not valid_box(visible,shape):return None
    return (x1,y1,x2,y2),visible,((visible[2]-visible[0])*(visible[3]-visible[1]))/((x2-x1)*(y2-y1))

def box_iou(a,b):
    inter=max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))
    denom=(a[2]-a[0])*(a[3]-a[1])+(b[2]-b[0])*(b[3]-b[1])-inter
    return inter/denom if denom>0 else 0.

def same_visual_location(a,b):
    return box_iou(a,b)>=.48 or np.linalg.norm(center(a)-center(b))<=max(7.,.48*min(wh(a)))

def edge_sides(b,shape):
    H,W=shape[:2]
    return (b[0]<0,b[1]<0,b[2]>W,b[3]>H)

def texture_level(template):
    _,std=cv2.meanStdDev(template)
    return float(np.mean(std))

def fast_appearance(template,patch):
    if template.shape!=patch.shape:return 0.
    mae=sum(cv2.mean(cv2.absdiff(template,patch))[:3])/(3.*255.)
    if texture_level(template)<5.:
        return max(0.,1.-2.5*mae)
    raw=float(cv2.matchTemplate(patch,template,cv2.TM_CCOEFF_NORMED)[0,0])
    return max(0.,min(1.,raw-.28*mae)) if math.isfinite(raw) else 0.

def response(search,template):
    flat=texture_level(template)<5.
    r=cv2.matchTemplate(search,template,cv2.TM_SQDIFF_NORMED if flat else cv2.TM_CCOEFF_NORMED)
    if flat:r=1.-r
    np.nan_to_num(r,copy=False,nan=-2.,posinf=-2.,neginf=-2.)
    return r

def peaks(r,w,h,n=3):
    for _ in range(n):
        _,value,_,loc=cv2.minMaxLoc(r)
        if value<.35:return
        x,y=loc
        yield x,y,float(value)
        sx,sy=max(3,int(w*.7)),max(3,int(h*.7))
        r[max(0,y-sy):min(r.shape[0],y+sy+1),max(0,x-sx):min(r.shape[1],x+sx+1)]=-2.

class PartialAnchorTracker(AnchorTracker):
    def __init__(self,rgb,bbox,observation_ms,params=P2):
        super().__init__(rgb,bbox,observation_ms,params.base)
        self.p2=params;self.full_box=tuple(float(x) for x in bbox)
        self.pending_jump=None;self.pending_local=None
        self._prepared_templates={}
        self.ever_similar=False
        self.initially_unique=self.initial_uniqueness(rgb)
        self.ever_similar=not self.initially_unique

    def withdraw(self,reason):
        super().withdraw(reason)
        self.pending_jump=None;self.pending_local=None

    def scaled_templates(self,w,h):
        key=(w,h)
        if key not in self._prepared_templates:
            self._prepared_templates[key]=(cv2.resize(self.template,key,interpolation=cv2.INTER_LINEAR),
                                             cv2.resize(self.original,key,interpolation=cv2.INTER_LINEAR))
        return self._prepared_templates[key]

    def measure(self,rgb,b):
        """Score the corresponding visible template slice; retain full geometry."""
        hit=intersection(b,rgb.shape)
        if hit is None:return None
        full,visible,frac=hit
        if frac<self.p2.visible_fraction_min:return None
        x1,y1,x2,y2=full;vx1,vy1,vx2,vy2=visible
        w,h=x2-x1,y2-y1
        # Avoid unexpected huge resize or subpixel pathological boxes.
        if w>max(self.shape[:2]) or h>max(self.shape[:2]):return None
        t,o=self.scaled_templates(w,h)
        t=t[vy1-y1:vy2-y1,vx1-x1:vx2-x1]
        o=o[vy1-y1:vy2-y1,vx1-x1:vx2-x1]
        patch=rgb[vy1:vy2,vx1:vx2]
        if t.size==0 or o.size==0 or t.shape!=patch.shape:return None
        tex=texture_level(o)
        return {"full":tuple(float(x) for x in full),"visible":tuple(float(x) for x in visible),
                "fraction":float(frac),"appearance":fast_appearance(t,patch),
                "original":fast_appearance(o,patch),"texture":tex}

    def refine_full(self,rgb,xy,w,h,radius):
        H,W=rgb.shape[:2];x,y=xy
        x1=max(0,int(math.floor(x-radius)));y1=max(0,int(math.floor(y-radius)))
        x2=min(W,int(math.ceil(x+w+radius)));y2=min(H,int(math.ceil(y+h+radius)))
        s=rgb[y1:y2,x1:x2]
        if s.shape[0]<h or s.shape[1]<w:return None
        t,_=self.scaled_templates(w,h)
        _,_,_,loc=cv2.minMaxLoc(response(s,t))
        return make_box(loc[0]+x1,loc[1]+y1,w,h)

    def coarse_global(self,rgb):
        """One bounded half-size coarse search, full-resolution recheck of peaks."""
        H,W=rgb.shape[:2];w,h=(max(3,int(round(z))) for z in wh(self.full_box))
        scale=self.p2.broad_downsample
        sw,sh=max(1,int(round(W*scale))),max(1,int(round(H*scale)))
        tw,th=max(3,int(round(w*scale))),max(3,int(round(h*scale)))
        if tw>=sw or th>=sh:return []
        rs=cv2.resize(rgb,(sw,sh),interpolation=cv2.INTER_AREA)
        tp=cv2.resize(self.template,(tw,th),interpolation=cv2.INTER_AREA)
        rr=response(rs,tp);proposals=[]
        for x,y,val in peaks(rr,tw,th,5):
            if val<.66:break
            full=self.refine_full(rgb,(x/scale,y/scale),w,h,self.p2.broad_refine_px)
            if full is None:continue
            r=self.measure(rgb,full)
            if r is None or r["fraction"]!=1.:continue
            if any(same_visual_location(r["visible"],v["visible"]) for v in proposals):continue
            proposals.append(r)
        proposals.sort(key=lambda a:a["appearance"],reverse=True)
        return proposals

    def initial_uniqueness(self,rgb):
        if texture_level(self.original)<6.:return False
        candidates=self.coarse_global(rgb)
        if not candidates or not same_visual_location(candidates[0]["visible"],self.bbox):
            return False
        return not any(not same_visual_location(x["visible"],self.bbox) and
                       x["appearance"]>=self.p2.similar_mark_min for x in candidates)

    def flow_full(self,gray,radius):
        x1,y1,x2,y2=map(int,map(round,self.bbox))
        mask=np.zeros(self.gray.shape,np.uint8);mask[y1:y2,x1:x2]=255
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
        b=tuple(float(x) for x in (np.array(self.full_box)+np.tile(med,2)))
        if intersection(b,self.shape) is None:return None,len(inliers),False
        return b,len(inliers),len(inliers)>=5 and len(inliers)/len(a)>=.55

    def full_templates(self,rgb,pred,radius):
        H,W=rgb.shape[:2];w0,h0=wh(self.full_box)
        x1=max(0,int(math.floor(pred[0]-radius-w0*.75)));y1=max(0,int(math.floor(pred[1]-radius-h0*.75)))
        x2=min(W,int(math.ceil(pred[0]+radius+w0*.75)));y2=min(H,int(math.ceil(pred[1]+radius+h0*.75)))
        region=rgb[y1:y2,x1:x2];rows=[]
        if region.size==0:return rows
        for sc in self.p.scales:
            w,h=max(3,int(round(w0*sc))),max(3,int(round(h0*sc)))
            if w>region.shape[1] or h>region.shape[0]:continue
            tp,_=self.scaled_templates(w,h)
            for x,y,raw in peaks(response(region,tp),w,h,3):
                rows.append((make_box(x+x1,y+y1,w,h),"full_template"))
        return rows

    def crop_lengths(self,n,inc):
        step=max(2,int(round(n/self.p2.crop_grid_steps)))
        lengths=set(range(max(3,int(math.ceil(n*self.p2.visible_fraction_min))),n,step))
        lengths.add(max(3,min(n-1,int(round(inc)))))
        lengths.add(n-1)
        return sorted(x for x in lengths if 3<=x<n and x/n>=self.p2.visible_fraction_min)

    def partial_templates(self,rgb,pred,elapsed,flow):
        """Scan short edge strips with slices of the full visual template."""
        H,W=rgb.shape[:2];w,h=(max(3,int(round(z))) for z in wh(self.full_box))
        x,y=pred
        predicted=make_box(x-w/2,y-h/2,w,h)
        old=self.full_box
        margin=self.p2.edge_search_px+min(55.,float(np.linalg.norm(self.vel))*elapsed*.45)
        left=(predicted[0]<margin or old[0]<margin)
        top=(predicted[1]<margin or old[1]<margin)
        right=(predicted[2]>W-margin or old[2]>W-margin)
        bottom=(predicted[3]>H-margin or old[3]>H-margin)
        if not any((left,top,right,bottom)):return []
        full_template,_=self.scaled_templates(w,h)
        result=[]
        # Limit perpendicular search so masking does not become a global object detector.
        spread=min(self.p.maximum_search_radius_px,self.p2.edge_search_px+min(75.,float(np.linalg.norm(self.vel))*elapsed))
        ya=max(0,int(y-h*.5-spread));yb=min(H,int(y+h*.5+spread)+1)
        xa=max(0,int(x-w*.5-spread));xb=min(W,int(x+w*.5+spread)+1)
        if yb-ya>=h:
            for side,on in (("left",left),("right",right)):
                if not on:continue
                predicted_inc=(predicted[2] if side=="left" else W-predicted[0])
                lengths=self.crop_lengths(w,predicted_inc)
                for k in lengths:
                    tp=full_template[:,w-k:] if side=="left" else full_template[:,:k]
                    strip=rgb[ya:yb,:k] if side=="left" else rgb[ya:yb,W-k:]
                    for xx,yy,val in peaks(response(strip,tp),k,h,2):
                        if val<.64:continue
                        f=make_box(k-w if side=="left" else W-k,ya+yy,w,h)
                        result.append((f,"partial_"+side))
        if xb-xa>=w:
            for side,on in (("top",top),("bottom",bottom)):
                if not on:continue
                predicted_inc=(predicted[3] if side=="top" else H-predicted[1])
                for k in self.crop_lengths(h,predicted_inc):
                    tp=full_template[h-k:,:] if side=="top" else full_template[:k,:]
                    strip=rgb[:k,xa:xb] if side=="top" else rgb[H-k:,xa:xb]
                    for xx,yy,val in peaks(response(strip,tp),w,k,2):
                        if val<.64:continue
                        f=make_box(xa+xx,k-h if side=="top" else H-k,w,h)
                        result.append((f,"partial_"+side))
        # Reverse local strip matching provides precise sub-grid crop offsets:
        # query a small current border strip guaranteed to fit the hypothesized
        # visible fraction, correlate it back into the full trusted template,
        # and verify the resulting entire visible slice. Perpendicular positions
        # are sampled around the predicted center, unrelated to any specific task.
        qwidth=max(3,int(math.ceil(w*self.p2.visible_fraction_min)))
        qheight=max(3,int(math.ceil(h*.45)))
        if qwidth<=w and qheight<=h:
            for side,on in (("left",left),("right",right)):
                if not on:continue
                sx=0 if side=="left" else W-qwidth
                for offset in (-.24*h,0.,.24*h):
                    sy=max(0,min(H-qheight,int(round(y-qheight*.5+offset))))
                    query=rgb[sy:sy+qheight,sx:sx+qwidth]
                    for u,v,raw in peaks(response(full_template,query),qwidth,qheight,2):
                        if raw<.70:continue
                        b=make_box(sx-u,sy-v,w,h);sides=edge_sides(b,rgb.shape)
                        if sides[0] if side=="left" else sides[2]:
                            result.append((b,"partial_reverse_"+side))
        qwidth=max(3,int(math.ceil(w*.45)))
        qheight=max(3,int(math.ceil(h*self.p2.visible_fraction_min)))
        if qwidth<=w and qheight<=h:
            for side,on in (("top",top),("bottom",bottom)):
                if not on:continue
                sy=0 if side=="top" else H-qheight
                for offset in (-.24*w,0.,.24*w):
                    sx=max(0,min(W-qwidth,int(round(x-qwidth*.5+offset))))
                    query=rgb[sy:sy+qheight,sx:sx+qwidth]
                    for u,v,raw in peaks(response(full_template,query),qwidth,qheight,2):
                        if raw<.70:continue
                        b=make_box(sx-u,sy-v,w,h);sides=edge_sides(b,rgb.shape)
                        if sides[1] if side=="top" else sides[3]:
                            result.append((b,"partial_reverse_"+side))
        # Corner clipping: any permitted visible fraction >=f implies that
        # at least f of each dimension survives. Use a fixed small screen-corner
        # patch as the query against the full template (reverse correlation) to
        # recover precise crop offsets, then verify the *entire* visible slice.
        # This avoids a costly dense 2D search over nonexistent screen pixels.
        kw=max(3,int(math.ceil(w*self.p2.visible_fraction_min)))
        kh=max(3,int(math.ceil(h*self.p2.visible_fraction_min)))
        if (left or right) and (top or bottom) and kw<=w and kh<=h:
            for horizontal,has_h in (("left",left),("right",right)):
                for vertical,has_v in (("top",top),("bottom",bottom)):
                    if not has_h or not has_v:continue
                    sx=0 if horizontal=="left" else W-kw
                    sy=0 if vertical=="top" else H-kh
                    query=rgb[sy:sy+kh,sx:sx+kw]
                    for u,v,raw in peaks(response(full_template,query),kw,kh,3):
                        if raw<.67:continue
                        b=make_box(sx-u,sy-v,w,h)
                        sides=edge_sides(b,rgb.shape)
                        if (sides[0] if horizontal=="left" else sides[2]) and (sides[1] if vertical=="top" else sides[3]):
                            result.append((b,"partial_corner_reverse"))
        # Small direct grid near prediction/flow is additional evidence, not
        # permission to invent the invisible portion.
        if (left or right) and (top or bottom):
            origins=[predicted,flow] if flow is not None else [predicted]
            for b in origins:
                for dx in (-12.,0.,12.):
                    for dy in (-12.,0.,12.):
                        f=tuple(z+k for z,k in zip(b,(dx,dy,dx,dy)))
                        if sum(edge_sides(f,rgb.shape))>=2:result.append((f,"partial_corner"))
        if intersection(predicted,rgb.shape) is not None and any(edge_sides(predicted,rgb.shape)):
            result.append((predicted,"partial_prediction"))
        return result

    def shortlist(self,rgb,pred,radius,elapsed,flow,flow_reliable):
        candidates=self.full_templates(rgb,pred,radius)
        candidates.extend(self.partial_templates(rgb,pred,elapsed,flow))
        if flow is not None:candidates.append((flow,"flow_full"))
        scored=[];seen=set()
        for b,source in candidates:
            key=tuple(map(round,b))
            if key in seen:continue
            seen.add(key)
            m=self.measure(rgb,b)
            if m is None:continue
            near_flow=bool(flow is not None and np.linalg.norm(center(m["full"])-center(flow))<=max(5.,.34*min(wh(m["full"]))))
            if m["fraction"]<1.:
                if (m["appearance"]<self.p2.partial_appearance_min or m["original"]<self.p2.partial_original_min or
                    (m["texture"]<self.p2.partial_texture_min and not (near_flow and flow_reliable))):continue
            elif m["appearance"]<self.p.min_appearance or m["original"]<self.p.min_original_appearance:continue
            dist=float(np.linalg.norm(center(m["full"])-pred))
            m.update(source=source,near_flow=near_flow,
                     score=m["appearance"]-self.p.position_penalty*min(1.,dist/max(1.,radius))+
                     (self.p.flow_bonus if near_flow and flow_reliable else 0.))
            scored.append(m)
        scored.sort(key=lambda v:v["score"],reverse=True)
        if scored:
            best=scored[0]
            other=next((r for r in scored[1:] if not same_visual_location(r["visible"],best["visible"])),None)
            if other and best["fraction"]==1. and other["fraction"]==1. and other["appearance"]>=self.p2.similar_mark_min:
                self.ever_similar=True
            return best,other
        return None,None

    def make_hold(self,ts,reason,retain_jump=False,retain_local=False):
        self.ts=ts;self.lost+=1;self.reason=reason
        if not retain_jump:self.pending_jump=None
        if not retain_local:self.pending_local=None
        return None,reason

    def accept(self,rgb,gray,ts,row,source,points,other=None,broader=False):
        elapsed=ts-self.last_seen_ts
        prev=center(self.full_box);c=center(row["full"])
        self.vel=.55*self.vel+.45*(c-prev)/max(1.,elapsed)
        self.bbox=row["visible"];self.full_box=row["full"];self.gray=gray
        self.ts=ts;self.last_seen_ts=ts;self.lost=0;self.pending_jump=None;self.pending_local=None
        # Never learn from partly visible background, uncertain or jump-candidate frames.
        if row["fraction"]==1. and not broader and row["appearance"]>=self.p.update_appearance and row["original"]>=self.p.update_appearance:
            pch=same_size(pixels(rgb,self.bbox),self.template)
            self.template=cv2.addWeighted(self.template,1.-self.p.adaptation_alpha,pch,self.p.adaptation_alpha,0.)
        self.reason="fresh_partial_visual_anchor" if row["fraction"]<1. else ("unique_multiframe_visual_recovery" if broader else "fresh_confident_visual_anchor")
        return PartialEstimate(self.bbox,float(row["appearance"]),source,float(row["appearance"]),
               float(other["score"]) if other is not None and "score" in other else None,int(points),
               self.full_box,float(row["fraction"]),bool(self.initially_unique),bool(broader)),self.reason

    def broad_recovery(self,rgb,gray,ts,pred,elapsed,edge_risk,points):
        # A previously unique appearance plus two recent consistent unique
        # observations is required; never reacquire an already exiting edge.
        if not self.initially_unique or self.ever_similar or edge_risk:
            return self.make_hold(ts,"identity_not_unique_or_recent_edge_exit")
        candidates=self.coarse_global(rgb)
        if not candidates:
            return self.make_hold(ts,"no_broad_appearance_match")
        best=candidates[0]
        alt=next((r for r in candidates[1:] if not same_visual_location(r["visible"],best["visible"])),None)
        if alt is not None and alt["appearance"]>=self.p2.similar_mark_min:
            self.ever_similar=True
        if (best["appearance"]<self.p2.broad_match_min or best["original"]<self.p2.broad_original_min or
            (alt is not None and best["appearance"]-alt["appearance"]<self.p2.broad_competitor_margin) or self.ever_similar):
            return self.make_hold(ts,"broad_match_absent_or_ambiguous")
        if self.pending_jump is not None:
            prior=self.pending_jump;dt=ts-prior["ts"]
            # Consecutive unique observations with plausible finite displacement.
            # Direction may reverse (generic bounce); a new far teleport is not
            # accepted beyond the bounded maximum displacement.
            if 0<dt<=self.p.max_observation_gap_ms and np.linalg.norm(center(best["full"])-center(prior["box"]))<=self.p2.broad_max_step_px:
                return self.accept(rgb,gray,ts,best,"unique_multiframe_reacquire",points,broader=True)
        if np.linalg.norm(center(best["full"])-center(self.full_box))>self.p2.broad_max_step_px:
            return self.make_hold(ts,"broad_displacement_beyond_bound")
        self.pending_jump={"box":best["full"],"ts":ts}
        return self.make_hold(ts,"unique_jump_needs_second_observation",retain_jump=True)

    def update(self,rgb,observation_ms):
        if self.closed:return None,self.reason
        if rgb.shape!=self.shape or rgb.dtype!=np.uint8:
            self.withdraw("bad_rgb_shape");return None,self.reason
        if not isinstance(observation_ms,(float,int)) or not math.isfinite(observation_ms):
            self.withdraw("bad_observation_time");return None,self.reason
        ts=float(observation_ms);dt=ts-self.ts;elapsed=ts-self.last_seen_ts
        if dt<=0 or dt>self.p.max_observation_gap_ms or ts-self.first_ts>self.p.max_anchor_age_ms:
            self.withdraw("observation_gap_or_anchor_age");return None,self.reason
        if elapsed>self.p.max_reacquisition_gap_ms:
            self.withdraw("long_unverified_target_gap");return None,self.reason
        self._prepared_templates={}
        gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
        pred=center(self.full_box)+self.vel*min(500.,elapsed)
        w,h=wh(self.full_box)
        predicted=make_box(pred[0]-w/2,pred[1]-h/2,w,h)
        radius=min(self.p.maximum_search_radius_px,max(self.p.search_radius_px,self.p.search_radius_px+float(np.linalg.norm(self.vel))*min(300.,elapsed)))
        flow,points,reliable=self.flow_full(gray,radius) if self.lost==0 else (None,0,False)
        edge_risk=any(edge_sides(self.full_box,self.shape)) or any(edge_sides(predicted,self.shape))
        best,other=self.shortlist(rgb,pred,radius,elapsed,flow,reliable)
        if self.pending_jump is not None and not edge_risk:
            # Complete sequence confirmation with global uniqueness, instead of
            # trusting one pending patch to overwrite identity.
            return self.broad_recovery(rgb,gray,ts,pred,elapsed,edge_risk,points)
        if best is None:
            if edge_risk and intersection(predicted,self.shape) is None:
                self.withdraw("predicted_full_exit_without_visible_evidence");return None,self.reason
            if not edge_risk:
                return self.broad_recovery(rgb,gray,ts,pred,elapsed,edge_risk,points)
            return self.make_hold(ts,"no_visible_partial_or_full_appearance")
        score=best["score"];near_flow=best["near_flow"]
        diag=math.hypot(*wh(self.full_box))
        # If the prior target is clipped while moving outward, a sudden full
        # interior look-alike moving *against* that trajectory is not enough
        # evidence of same identity (it can be another entering object after
        # full exit). Require a new semantic anchor rather than reverse a
        # partially observed identity on appearance alone.
        old_sides=edge_sides(self.full_box,self.shape)
        out_vec=np.array([(-1. if old_sides[0] and self.vel[0]<-.01 else 0.)+
                          (1. if old_sides[2] and self.vel[0]>.01 else 0.),
                          (-1. if old_sides[1] and self.vel[1]<-.01 else 0.)+
                          (1. if old_sides[3] and self.vel[1]>.01 else 0.)],dtype=np.float32)
        if np.linalg.norm(out_vec)>0:
            step=center(best["full"])-center(self.full_box)
            pred_visible=intersection(predicted,self.shape)
            low_predicted_visibility=pred_visible is None or pred_visible[2]<self.p2.visible_fraction_min
            if best["fraction"]>=.95 and np.dot(step,out_vec)<-max(4.,.12*diag):
                self.withdraw("edge_exit_reverse_identity_unverified");return None,self.reason
            if low_predicted_visibility and np.linalg.norm(center(best["full"])-pred)>max(12.,.45*diag) and not (near_flow and reliable):
                self.withdraw("edge_exit_unconfirmed_residual");return None,self.reason
        corridor=max(34.,.85*diag+.24*radius+.35*float(np.linalg.norm(self.vel))*min(300.,elapsed))
        if best["fraction"]<1.:corridor+=self.p2.partial_motion_extra_px
        if np.linalg.norm(center(best["full"])-pred)>corridor and not (near_flow and reliable):
            return self.broad_recovery(rgb,gray,ts,pred,elapsed,edge_risk,points)
        if other is not None and score-other["score"]<self.p.distinct_margin and not (near_flow and reliable and not other["near_flow"]):
            return self.make_hold(ts,"ambiguous_distinct_candidate")
        if self.lost:
            if best["appearance"]<self.p.min_reacquire_appearance:
                return self.make_hold(ts,"weak_local_reacquisition")
            if self.pending_local is None or np.linalg.norm(center(best["full"])-center(self.pending_local))>max(60.,1.45*min(wh(best["full"]))):
                self.pending_local=best["full"]
                return self.make_hold(ts,"local_reacquire_needs_second_observation",retain_local=True)
        source=("partial_flow" if best["fraction"]<1. and reliable and near_flow else best["source"])
        return self.accept(rgb,gray,ts,best,source,points,other,False)
