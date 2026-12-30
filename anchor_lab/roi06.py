"""Foreground-relative local ROI and a conservative visible-edge identity lifecycle.

The initial mask is evidence, not a complete image of a possibly clipped
instance. A raw template similarity can be excellent on static background. This
variant requires current discriminative foreground pixels relative to a bounded
negative ring. It never creates or silently widens a lease. No scene state,
title knowledge, semantic labels, or actuator.
"""
from dataclasses import dataclass
import cv2,numpy as np
from .roi05 import RoiAnchorTracker,RoiEstimate,RP

@dataclass(frozen=True)
class ForegroundParams:
    ring_px:int=7
    max_positive_samples:int=256
    max_negative_samples:int=128
    negative_bins:int=24
    initial_contrast_rmse:float=11.
    minimum_distinct_positive:int=8
    minimum_visible_positive:int=5
    foreground_vote_fraction:float=.48
    foreground_total_fraction:float=.24
    patch_margin_fraction:float=.15
    max_positive_rmse:float=44.
    edge_band_px:int=3
    edge_motion_min_px:float=1.
    edge_support_expand_tolerance:float=.12
    edge_reversal_vote_fraction:float=.72
    edge_reversal_motion_frames:int=2

FP=ForegroundParams()

def sampled_coords(mask,n):
    ys,xs=np.nonzero(mask)
    if len(xs)>n:
        ii=np.linspace(0,len(xs)-1,n,dtype=np.int64);ys=ys[ii];xs=xs[ii]
    return ys.astype(np.int32),xs.astype(np.int32)

def palette(pixels,n):
    """Bounded quantized negative palette, using all sampled actual RGB only."""
    pixels=np.asarray(pixels,dtype=np.float32).reshape(-1,3)
    if not len(pixels):return np.empty((0,3),np.float32)
    keys=(pixels.astype(np.int32)//16);codes=keys[:,0]*256+keys[:,1]*16+keys[:,2]
    unique,inv,counts=np.unique(codes,return_inverse=True,return_counts=True)
    sums=np.column_stack([np.bincount(inv,weights=pixels[:,i]) for i in range(3)])
    keep=np.argsort(-counts,kind='stable')[:n]
    return (sums[keep]/counts[keep,None]).astype(np.float32)

def nearest_rmse(p,neg):
    if not len(p) or not len(neg):return np.full(len(p),np.inf,np.float32)
    delta=p[:,None,:]-neg[None,:,:];return np.sqrt(np.min(np.mean(delta*delta,axis=2),axis=1))

class ForegroundRoiTracker(RoiAnchorTracker):
    def __init__(self,rgb,geometry,observation_ms,lease=None,params=RP,foreground_params=FP):
        super().__init__(rgb,geometry,observation_ms,lease=lease,params=params)
        self.fp=foreground_params;x,y,_,_=self.full;pad=self.fp.ring_px
        padded=np.zeros((self.h+2*pad,self.w+2*pad),np.uint8);padded[pad:pad+self.h,pad:pad+self.w]=(self.mask>0).astype(np.uint8)
        near=cv2.dilate(padded,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*pad+1,2*pad+1)))>0
        # Exclude footprint and its two-pixel uncertainty band, not pixels
        # labeled as background simply because a clipped mask ends at screen.
        inner=cv2.dilate(padded,np.ones((5,5),np.uint8))>0
        ny,nx=sampled_coords(near & ~inner,self.fp.max_negative_samples)
        self.nx,self.ny=nx-pad,ny-pad
        py,px=sampled_coords(self.mask>0,self.fp.max_positive_samples)
        self.positive_rgb=self.template[py,px].astype(np.float32)
        self.px,self.py=px,py
        self.initial_neg=self.negative_palette(rgb,x,y)
        contrast=nearest_rmse(self.positive_rgb,self.initial_neg)
        distinct=np.isfinite(contrast)&(contrast>=self.fp.initial_contrast_rmse)
        self.px,self.py,self.positive_rgb,self.positive_contrast=px[distinct],py[distinct],self.positive_rgb[distinct],contrast[distinct]
        self.positive_n=len(self.px)
        self.edge_state='initially_clipped_unknown_extent' if self.edge_sides(self.full) else 'interior'
        self.outward_sides=set();self.edge_last_support=1.;self.reversal_count=0
        self.last_certificate=self.certificate(rgb,self.full);self.retired=False
        if not self.last_certificate['passed']:
            self.withdraw('initial_foreground_certificate_unavailable')
    def negative_pixels(self,rgb,x,y):
        xx=x+self.nx;yy=y+self.ny;z=(xx>=0)&(xx<self.W)&(yy>=0)&(yy<self.H)
        return rgb[yy[z],xx[z]].astype(np.float32)
    def negative_palette(self,rgb,x,y):
        return palette(self.negative_pixels(rgb,x,y),self.fp.negative_bins)
    def edge_sides(self,full):
        a,b,c,d=full;p=self.fp.edge_band_px;return {k for k,flag in [('left',a<=p),('right',c>=self.W-p),('top',b<=p),('bottom',d>=self.H-p)] if flag}
    @staticmethod
    def outward_step(side,delta):return {'left':-delta[0],'right':delta[0],'top':-delta[1],'bottom':delta[1]}[side]
    def trace(self):
        t=super().trace();t.update(edgeLifecycle=self.edge_state,edgeOutwardSides=sorted(self.outward_sides),initialDistinctForegroundSamples=self.positive_n,visualCertificate=self.last_certificate,retired=self.retired);return t
    def withdraw(self,reason):
        self.retired=True;self.edge_state='retired';super().withdraw(reason)
    def retire(self,reason):
        self.withdraw(reason);return None,reason
    def certificate(self,rgb,full):
        # Fixed upper bound on sampled points and palette. Current points must
        # still positively fit their initial foreground AND be distinguishable
        # from the initial/current nearby negative ring; appearance consensus
        # with a plain background is specifically insufficient.
        x,y=map(int,full[:2]);xx=x+self.px;yy=y+self.py
        valid=(xx>=0)&(xx<self.W)&(yy>=0)&(yy<self.H)
        n=int(np.count_nonzero(valid));total=self.positive_n
        report={'initialDistinct':total,'visibleDistinct':n,'foregroundVotes':0,'visibleVoteFraction':0.,'totalVoteFraction':0.,'visibleFraction':n/max(1,total),'negativePaletteAvailable':False,'passed':False}
        if total<self.fp.minimum_distinct_positive or n<self.fp.minimum_visible_positive:return report
        actual=rgb[yy[valid],xx[valid]].astype(np.float32);initial=self.positive_rgb[valid];initial_contrast=self.positive_contrast[valid]
        local=self.negative_pixels(rgb,x,y)
        if not len(local) or not len(self.initial_neg):return report
        report['negativePaletteAvailable']=True
        err=np.sqrt(np.mean((actual-initial)**2,axis=1))
        neg0=nearest_rmse(actual,self.initial_neg)
        # The current ring can contain newly exposed parts of the *same*
        # clipped object. A single contaminant cannot erase genuine contrast.
        # Use current ring majority (median) and the stricter initial palette.
        dd=actual[:,None,:]-local[None,:,:];neg1=np.sqrt(np.median(np.mean(dd*dd,axis=2),axis=1))
        # A candidate indistinguishable from the initial negative palette or
        # the majority of the current ring is not positive visual evidence.
        neg=np.minimum(neg0,neg1)
        # A relative margin rather than a stricter global template RMSE. Low
        # contrast targets can pass at their genuine current pixel matches.
        margin=np.maximum(2.,self.fp.patch_margin_fraction*initial_contrast)
        votes=(err<=self.fp.max_positive_rmse)&(err+margin<=neg)
        count=int(np.count_nonzero(votes));vf=count/n;tf=count/total
        report.update(foregroundVotes=count,visibleVoteFraction=round(vf,6),totalVoteFraction=round(tf,6),medianForegroundRmse=round(float(np.median(err)),5),medianNegativeRmse=round(float(np.median(neg)),5),passed=bool(vf>=self.fp.foreground_vote_fraction and tf>=self.fp.foreground_total_fraction))
        return report
    def update(self,rgb,observation_ms,deadline_ns=None):
        if self.closed:return None,self.reason
        prior_full=self.full;prior_point=self.point.copy()
        estimation,reason=super().update(rgb,observation_ms,deadline_ns=deadline_ns)
        if estimation is None:
            if self.closed:self.retired=True;self.edge_state='retired'
            return estimation,reason
        if self.remaining(deadline_ns)<=self.p.deadline_reserve_ms:return self.retire('foreground_certificate_deadline')
        cert=self.certificate(rgb,self.full);self.last_certificate=cert
        if not cert['passed']:return self.retire('foreground_certificate_not_distinguishable_from_background')
        delta=self.point-prior_point;active_edges=self.edge_sides(self.full)|self.edge_sides(prior_full)
        outward={s for s in active_edges if self.outward_step(s,delta)>=self.fp.edge_motion_min_px}
        previous_outward=set(self.outward_sides);support=cert['totalVoteFraction'];expanded=support>self.edge_last_support+self.fp.edge_support_expand_tolerance
        # A clipped outward-moving target has a lifecycle; a larger, inward
        # template hit is not automatic proof that it survived. Require
        # continuous current foreground and geometrically consistent inward
        # motion on two consecutive samples. We retain identity but do not
        # propose an input during the first reversible-certificate hold.
        reverse={s for s in previous_outward if self.outward_step(s,delta)<=-self.fp.edge_motion_min_px}
        inconsistent=previous_outward and expanded and not reverse and not outward
        if inconsistent:return self.retire('edge_support_reexpansion_without_visible_reversal')
        if reverse and not outward:
            self.reversal_count+=1;self.edge_state='edge_reversal_confirmation'
            if cert['visibleVoteFraction']<self.fp.edge_reversal_vote_fraction:return self.retire('edge_reversal_lacks_foreground_consensus')
            if self.reversal_count<self.fp.edge_reversal_motion_frames:
                self.edge_last_support=support
                self.reason='edge_reversal_waits_for_second_continuous_foreground_sample';return None,self.reason
            self.outward_sides.clear();self.reversal_count=0;self.edge_state='visible_reversal_confirmed'
        elif outward:
            self.outward_sides|=outward;self.reversal_count=0;self.edge_state='clipped_outward' if active_edges else 'outward'
        elif self.reversal_count and previous_outward:
            # Genuine stationary intervening frames are not a second reversal
            # sample; never issue a candidate on that unconfirmed hypothesis.
            self.edge_last_support=support;self.reason='edge_reversal_confirmation_pending';return None,self.reason
        elif not previous_outward and not active_edges:self.edge_state='interior'
        self.edge_last_support=support
        if self.remaining(deadline_ns)<=self.p.deadline_reserve_ms:return self.retire('foreground_certificate_deadline')
        self.reason='verified_relative_foreground_and_continuous_local_geometry'
        e=estimation
        return RoiEstimate(e.box,e.confidence,'foreground_certified_local_roi',e.appearance,e.alternative_score,e.flow_points,e.full_box,e.visible_fraction,e.search_radius_px,0,'relative_foreground_continuous_same_instance'),self.reason

