"""Deadline-bounded local incremental tracking from a verified point region.

No whole-screen/multi-scale search, no hidden state or title rules. Same-instance
only; after an unverified visual break the original lease cannot re-open. Output
is a proposal; the separate current-frame/version guard is still mandatory.
"""
from dataclasses import dataclass
import math,time,cv2,numpy as np
from .tracker import Estimate,valid_box
from .tracker03 import IdentityLease
from .geometry05 import Geometry,finite_point,iou

@dataclass(frozen=True)
class RoiParams:
    base_radius_px:int=9
    max_radius_px:int=54
    speed_floor_px_s:float=300.
    max_speed_px_s:float=1800.
    search_speed_factor:float=1.55
    max_observation_gap_ms:float=125.
    max_anchor_age_ms:float=2800.
    min_visible_fraction:float=.36
    max_mask_rmse:float=44.
    min_distinct_rmse_margin:float=5.5
    stationary_speed_px_s:float=40.
    min_motion_discontinuity_px:float=7.
    deadline_reserve_ms:float=2.
    partial_grid_radius_px:int=7
    partial_grid_step_px:int=3

RP=RoiParams()
@dataclass(frozen=True)
class RoiEstimate(Estimate):
    full_box:tuple=()
    visible_fraction:float=1.
    search_radius_px:int=0
    identity_generation:int=0
    identity_evidence:str='local_incremental_current_pixels'

class RoiAnchorTracker:
    def __init__(self,rgb,geometry,observation_ms,lease=None,params=RP):
        if not isinstance(geometry,Geometry) or not valid_box(geometry.box,rgb.shape):raise ValueError('verified bounded point geometry required')
        self.lease=lease if lease is not None else IdentityLease();self.p=params
        if not isinstance(self.lease,IdentityLease) or self.lease.mode!='same_instance':raise ValueError('ROI tracker supports same-instance lease only')
        if rgb.dtype!=np.uint8 or rgb.ndim!=3 or rgb.shape[2]!=3:raise ValueError('RGB shape')
        self.shape=rgb.shape;self.H,self.W=rgb.shape[:2]
        x1,y1,x2,y2=map(lambda v:int(round(v)),geometry.box);self.w=x2-x1;self.h=y2-y1
        if self.w<4 or self.h<4:raise ValueError('too small ROI geometry')
        if geometry.mask.shape!=(self.h,self.w) or np.count_nonzero(geometry.mask)<12:raise ValueError('invalid instance mask')
        self.mask=(geometry.mask>0).astype(np.uint8)*255;self.weight=np.ascontiguousarray(self.mask.astype(np.float32)/255.)
        self.template=np.ascontiguousarray(rgb[y1:y2,x1:x2].copy())
        self.mask_count=int(np.count_nonzero(self.mask));self.full=(x1,y1,x2,y2);self.point=np.array([(x1+x2)/2,(y1+y2)/2],dtype=np.float64)
        self.velocity=np.zeros(2,np.float64);self.start_ms=self.last_seen_ms=self.last_observation_ms=float(observation_ms)
        self.accepted=1;self.closed=False;self.reason='initial_point_geometry';self.search_radius=0
    def trace(self):return {'leaseMode':self.lease.mode,'generation':0,'state':'closed' if self.closed else 'tracking','evidence':self.reason,'acceptedSamples':self.accepted,'closed':self.closed,'searchRadiusPx':self.search_radius}
    def withdraw(self,reason):self.closed=True;self.reason=reason
    def hold(self,reason,close=False):
        self.reason=reason
        if close:self.closed=True
        return None,reason
    def remaining(self,deadline_ns):return math.inf if deadline_ns is None else (deadline_ns-time.perf_counter_ns())/1e6
    def visible(self,x,y):
        a,b=max(0,x),max(0,y);c,d=min(self.W,x+self.w),min(self.H,y+self.h)
        if a>=c or b>=d:return None
        return (a,b,c,d),(a-x,b-y,c-x,d-y)
    def candidate_rmse(self,rgb,x,y):
        v=self.visible(x,y)
        if v is None:return None
        b,t=v;a,b0,c,d=b;tx,ty,tx2,ty2=t
        m=self.mask[ty:ty2,tx:tx2]>0;n=int(np.count_nonzero(m));fraction=n/self.mask_count
        if fraction<self.p.min_visible_fraction or c-a<4 or d-b0<4:return None
        patch=rgb[b0:d,a:c];temp=self.template[ty:ty2,tx:tx2]
        diff=patch[m].astype(np.float32)-temp[m].astype(np.float32);rmse=float(np.sqrt(np.mean(diff*diff)))
        if not math.isfinite(rmse):return None
        return rmse,fraction,tuple(float(v) for v in b),(x,y,x+self.w,y+self.h)
    def search_full(self,rgb,pred,radius):
        tx=int(round(pred[0]-self.w/2));ty=int(round(pred[1]-self.h/2))
        x0=max(0,tx-radius);y0=max(0,ty-radius);x1=min(self.W-self.w,tx+radius);y1=min(self.H-self.h,ty+radius)
        if x1<x0 or y1<y0:return []
        roi=np.ascontiguousarray(rgb[y0:y1+self.h,x0:x1+self.w])
        if roi.shape[0]<self.h or roi.shape[1]<self.w:return []
        # One tiny masked single-scale matching operation in local predicted ROI.
        res=cv2.matchTemplate(roi,self.template,cv2.TM_SQDIFF,mask=self.weight)
        if res.ndim!=2 or not np.isfinite(res).any():return []
        work=np.where(np.isfinite(res),np.maximum(res,0),np.inf).astype(np.float32);out=[]
        sx=max(3,int(self.w*.55));sy=max(3,int(self.h*.55))
        for _ in range(3):
            v,_,loc,_=cv2.minMaxLoc(work)
            if not math.isfinite(v):break
            xx,yy=loc[0]+x0,loc[1]+y0;r=self.candidate_rmse(rgb,xx,yy)
            if r:out.append(r)
            lx,ly=loc;work[max(0,ly-sy):min(work.shape[0],ly+sy+1),max(0,lx-sx):min(work.shape[1],lx+sx+1)]=np.inf
        return out
    def search_partial(self,rgb,pred,radius,deadline_ns):
        x=int(round(pred[0]-self.w/2));y=int(round(pred[1]-self.h/2));r=min(self.p.partial_grid_radius_px,radius);step=self.p.partial_grid_step_px
        # We only inspect a tiny local set of plausible clipped geometries;
        # no re-identification on another screen region.
        coords=[];vals=range(-r,r+1,step)
        for dx in vals:
            for dy in vals:
                xx,yy=x+dx,y+dy
                if xx<0 or yy<0 or xx+self.w>self.W or yy+self.h>self.H:coords.append((xx,yy))
        if x<0 or y<0 or x+self.w>self.W or y+self.h>self.H:coords.append((x,y))
        out=[]
        for xx,yy in coords:
            if self.remaining(deadline_ns)<=self.p.deadline_reserve_ms:break
            r1=self.candidate_rmse(rgb,xx,yy)
            if r1:out.append(r1)
        if out:
            q=min(out,key=lambda v:v[0]);xx,yy=q[3][:2]
            for dx in (-1,0,1):
                for dy in (-1,0,1):
                    if self.remaining(deadline_ns)<=self.p.deadline_reserve_ms:break
                    r1=self.candidate_rmse(rgb,xx+dx,yy+dy)
                    if r1:out.append(r1)
        return out
    def update(self,rgb,observation_ms,deadline_ns=None):
        if self.closed:return None,self.reason
        if not isinstance(rgb,np.ndarray) or rgb.dtype!=np.uint8 or rgb.shape!=self.shape:return self.hold('invalid_roi_frame',True)
        if not isinstance(observation_ms,(int,float)) or not math.isfinite(observation_ms):return self.hold('invalid_observation_time',True)
        ts=float(observation_ms);dt=ts-self.last_seen_ms
        if ts<=self.last_observation_ms or dt<=0:return self.hold('stale_or_repeated_observation',True)
        self.last_observation_ms=ts
        if ts-self.start_ms>self.p.max_anchor_age_ms or dt>self.p.max_observation_gap_ms:return self.hold('identity_evidence_gap_or_lease_expired',True)
        if self.remaining(deadline_ns)<=self.p.deadline_reserve_ms:return self.hold('deadline_no_current_visual_proposal')
        speed=float(np.linalg.norm(self.velocity));pred=self.point+self.velocity*(dt/1000.)
        radius=min(self.p.max_radius_px,max(self.p.base_radius_px,int(math.ceil(self.p.base_radius_px+self.p.search_speed_factor*max(speed,self.p.speed_floor_px_s)*dt/1000.))))
        self.search_radius=radius
        # No jump to new identity if predicted continuous motion has exited.
        predicted_visible=self.visible(int(round(pred[0]-self.w/2)),int(round(pred[1]-self.h/2)))
        if predicted_visible is None:return self.hold('predicted_complete_exit_no_reacquisition',True)
        candidates=self.search_full(rgb,pred,radius)
        near_edge=(pred[0]-self.w/2<radius or pred[0]+self.w/2>self.W-radius or pred[1]-self.h/2<radius or pred[1]+self.h/2>self.H-radius)
        if near_edge and self.remaining(deadline_ns)>self.p.deadline_reserve_ms:
            candidates+=self.search_partial(rgb,pred,radius,deadline_ns)
        if self.remaining(deadline_ns)<=self.p.deadline_reserve_ms:return self.hold('deadline_no_current_visual_proposal')
        # Remove duplicate neighboring hypotheses; rank actual masked RGB error
        # with a small continuity prior. No global reacquisition.
        if not candidates:return self.hold('current_local_geometry_disappeared',True)
        by={q[3]:q for q in candidates};rows=[]
        for q in by.values():
            rmse,frac,visible,full=q;cp=np.array([(full[0]+full[2])/2,(full[1]+full[3])/2],dtype=np.float64)
            resid=float(np.linalg.norm(cp-pred));step=float(np.linalg.norm(cp-self.point))
            if resid>radius+1 or step>max(9.,self.p.max_speed_px_s*dt/1000.+6):continue
            if self.accepted>=2 and speed<self.p.stationary_speed_px_s and step>max(self.p.min_motion_discontinuity_px,.55*math.hypot(self.w,self.h)) and iou(full,self.full)<.12:continue
            # A very small fragment alone is not evidence for another instance.
            if rmse>self.p.max_mask_rmse:continue
            score=rmse+resid*.15+(1-frac)*5.;rows.append((score,q,cp))
        if not rows:return self.hold('local_appearance_or_continuity_lost',True)
        rows.sort(key=lambda a:a[0]);best=rows[0];_,(rmse,frac,visible,full),cp=best
        other=next((v for v in rows[1:] if iou(v[1][3],full)<.20 and np.linalg.norm(v[2]-cp)>max(5.,.60*min(self.w,self.h))),None)
        if other is not None and other[0]-best[0]<self.p.min_distinct_rmse_margin:return self.hold('ambiguous_nearby_instance',True)
        if not valid_box(visible,rgb.shape):return self.hold('invalid_current_visible_geometry',True)
        if self.remaining(deadline_ns)<=self.p.deadline_reserve_ms:return self.hold('deadline_no_current_visual_proposal')
        delta=(cp-self.point)/(dt/1000.)
        self.velocity=(.50*self.velocity+.50*delta) if self.accepted>1 else delta
        v=float(np.linalg.norm(self.velocity))
        if v>self.p.max_speed_px_s:self.velocity*=self.p.max_speed_px_s/v
        self.point=cp;self.full=full;self.last_seen_ms=ts;self.accepted+=1;self.reason='verified_local_incremental_geometry'
        confidence=float(max(.70,min(1.,1.-rmse/150.)))
        return RoiEstimate(visible,confidence,'local_masked_roi',confidence,None if other is None else float(other[0]),0,tuple(map(float,full)),float(frac),radius,0,'incremental_same_instance'),self.reason
