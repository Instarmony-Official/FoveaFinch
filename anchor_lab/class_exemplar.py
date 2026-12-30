"""Generic positive/negative visual exemplars for a *separate* explicit class scope.
Never a same-instance re-identification or a gameplay-specific detector. A new
class member is localized on current RGB, confirmed against positive and forbidden
reference evidence, and only then eligible for a fresh same-instance lease.
"""
from dataclasses import dataclass,asdict
import cv2,numpy as np,math,time
from .geometry05 import propose,iou,Geometry,finite_point
from .roi06 import ForegroundRoiTracker,nearest_rmse,palette

# All tested native practice titles share this visible arena rectangle in the
# original 960x675 representation. Exclude native header/menu/footer entirely.
ARENA=(6,135,954,626)
@dataclass(frozen=True)
class ClassParams:
    min_geometry_side:int=12
    context_pad_ratio:float=.95
    max_pad:int=76
    min_pad:int=16
    alignment_radius:int=34
    alignment_rmse_limit:float=46.
    max_candidates:int=10
    sample_downscale:int=2
    refine_radius:int=5
    max_class_rmse:float=20.
    min_certificate_visible_vote:float=.55
    min_certificate_total_vote:float=.55
    contrast_difference:float=23.
    contrast_negative_palette_distance:float=12.
    min_contrast_samples:int=24
    max_contrast_samples:int=256
    contrast_vote_margin:float=3.
    required_contrast_vote_fraction:float=.72
    max_contrast_positive_median_rmse:float=36.
    distinctive_color_distance:float=18.
    minimum_exclusive_samples:int=12
    max_negative_match_fraction:float=.15
    max_context_rgb_rmse:float=37.
CP=ClassParams()

def extract(rgb,x,y,w,h,pad):
 a,b,c,d=x-pad,y-pad,x+w+pad,y+h+pad
 if a<0 or b<0 or c>rgb.shape[1] or d>rgb.shape[0]:return None
 return np.ascontiguousarray(rgb[b:d,a:c])

def context_coordinates(rgb,x,y,w,h,pad,arena=ARENA):
    yy,xx=np.indices((h+2*pad,w+2*pad));ax=x-pad+xx;ay=y-pad+yy;a,b,c,d=arena
    valid=(ax>=a)&(ax<c)&(ay>=b)&(ay<d)
    # Generic centered support of the two aligned visible exemplars. No title-
    # dependent direction or specific feature color.
    radial=((xx-(pad+w/2))/max(1,w*1.15))**2+((yy-(pad+h/2))/max(1,h*1.60))**2<=1.
    return valid,radial

def prep_match(image,template,mask):
    if image.shape[0]<template.shape[0] or image.shape[1]<template.shape[1]:return None
    score=cv2.matchTemplate(np.ascontiguousarray(image),np.ascontiguousarray(template),cv2.TM_SQDIFF,mask=np.ascontiguousarray(mask,dtype=np.float32));return np.where(np.isfinite(score),np.maximum(score,0.),np.inf).astype(np.float32)

def rmse_at(rgb,template,mask,x,y):
    h,w=mask.shape;patch=rgb[y:y+h,x:x+w];n=np.count_nonzero(mask)
    if patch.shape!=template.shape or n<12:return math.inf
    d=patch[mask>0].astype(np.float32)-template[mask>0].astype(np.float32);return float(np.sqrt(np.mean(d*d)))

class ExemplarMatcher:
    def __init__(self,positive_rgb,positive_point,negative_rgb,negative_point,params=CP):
        self.p=params
        a,ra=propose(positive_rgb,positive_point);b,rb=propose(negative_rgb,negative_point)
        self.positive_geometry=a;self.negative_geometry=b;self.reason='class_reference_geometry_unavailable';self.ready=False
        if a is None or b is None:return
        x,y,x2,y2=map(int,a.box);self.w=x2-x;self.h=y2-y;w,h=self.w,self.h
        if min(w,h)<params.min_geometry_side:return
        self.px=positive_point[0]-x;self.py=positive_point[1]-y;self.template=np.ascontiguousarray(positive_rgb[y:y2,x:x2]);self.mask=(a.mask>0).astype(np.uint8);self.ref_tracker=ForegroundRoiTracker(positive_rgb,a,0.);neg_tracker=ForegroundRoiTracker(negative_rgb,b,0.)
        if self.ref_tracker.closed or neg_tracker.closed:self.reason='class_reference_foreground_unavailable';return
        self.pad=max(params.min_pad,min(params.max_pad,int(round(params.context_pad_ratio*max(w,h)))));pad=self.pad
        self.pos_context=extract(positive_rgb,x,y,w,h,pad)
        if self.pos_context is None:self.reason='positive_context_outside_surface';return
        # Align the negative exemplar on the same local visual support, using
        # only the independently supplied negative semantic point. This is
        # generic translation alignment, not a hat/color/lanes detector.
        nx=int(round(negative_point[0]-self.px));ny=int(round(negative_point[1]-self.py));r=params.alignment_radius
        l=max(0,nx-r);t=max(0,ny-r);rr=min(negative_rgb.shape[1]-w,nx+r);bb=min(negative_rgb.shape[0]-h,ny+r)
        if rr<l or bb<t:return
        res=prep_match(negative_rgb[t:bb+h,l:rr+w],self.template,self.mask)
        if res is None:return
        v,_,loc,_=cv2.minMaxLoc(res);nx,ny=l+loc[0],t+loc[1];align=rmse_at(negative_rgb,self.template,self.mask,nx,ny)
        self.alignment_rmse=align;self.negative_aligned_box=(nx,ny,nx+w,ny+h)
        if align>params.alignment_rmse_limit:self.reason='negative_exemplar_alignment_uncertain';return
        self.neg_context=extract(negative_rgb,nx,ny,w,h,pad)
        if self.neg_context is None:self.reason='negative_context_outside_surface';return
        a1=self.pos_context.reshape(-1,3).astype(np.float32);b1=self.neg_context.reshape(-1,3).astype(np.float32);diff=np.sqrt(np.mean((a1-b1)**2,axis=1))
        v0,rad=context_coordinates(positive_rgb,x,y,w,h,pad);v1,_=context_coordinates(negative_rgb,nx,ny,w,h,pad)
        self.context_mask=(v0&v1&rad).reshape(-1)
        background=(v0&~rad).reshape(-1);negative_background=(v1&~rad).reshape(-1)
        if np.count_nonzero(background)<12 or np.count_nonzero(negative_background)<12:self.reason='insufficient_safe_context_background';return
        def sample_pixels(rows,n=512):return rows[np.linspace(0,len(rows)-1,min(n,len(rows)),dtype=np.int64)]
        pa=palette(sample_pixels(a1[background]),48);nb=palette(sample_pixels(b1[negative_background]),48)
        positive_palette=palette(sample_pixels(a1[self.context_mask],1024),64);negative_palette=palette(sample_pixels(b1[self.context_mask],1024),64)
        candidate=np.flatnonzero((diff>=params.contrast_difference)&self.context_mask)
        if len(candidate)==0:self.reason='no_distinct_positive_negative_pixels';return
        dpa=nearest_rmse(a1[candidate],pa);dnb=nearest_rmse(b1[candidate],nb);positive_unique=nearest_rmse(a1[candidate],negative_palette);negative_unique=nearest_rmse(b1[candidate],positive_palette)
        # Class-colors unique relative to the other whole object neighborhood,
        # and actually unlike their own surrounding background. This prevents
        # fixed-location grass, footer or unrelated texture from voting.
        positive_exclusive=(positive_unique>=params.distinctive_color_distance)&(dpa>=params.contrast_negative_palette_distance)
        negative_exclusive=(negative_unique>=params.distinctive_color_distance)&(dnb>=params.contrast_negative_palette_distance)
        keep=candidate[positive_exclusive|negative_exclusive]
        if len(keep)<params.min_contrast_samples:self.reason='insufficient_discriminative_class_pixels';return
        neg_values=candidate[negative_exclusive];pos_values=candidate[positive_exclusive]
        if max(len(neg_values),len(pos_values))<params.minimum_exclusive_samples:self.reason='no_class_exclusive_foreground_evidence';return
        def choose(indices,n):
            indices=np.sort(indices);return indices[np.linspace(0,len(indices)-1,min(n,len(indices)),dtype=np.int64)] if len(indices) else np.empty(0,np.int64)
        # Preserve both directions of evidence when available; no dominant
        # background region can drown a minority distinguishing feature.
        cap=params.max_contrast_samples;sel=np.unique(np.r_[choose(neg_values,cap//2 if len(pos_values) else cap),choose(pos_values,cap//2 if len(neg_values) else cap)])
        self.class_indices=sel;self.negative_exclusive=np.isin(sel,neg_values);self.positive_exclusive=np.isin(sel,pos_values);self.positive_values=a1[sel];self.negative_values=b1[sel]
        ds=params.sample_downscale;self.small_template=cv2.resize(self.template,(max(1,w//ds),max(1,h//ds)),interpolation=cv2.INTER_AREA);self.small_mask=cv2.resize(self.mask,(self.small_template.shape[1],self.small_template.shape[0]),interpolation=cv2.INTER_NEAREST)
        self.ready=True;self.reason='explicit_contrastive_class_exemplars_ready'
    def setup_summary(self):
        return {'ready':self.ready,'reason':self.reason,'positiveGeometry':list(self.positive_geometry.box) if self.positive_geometry else None,'negativeGeometry':list(self.negative_geometry.box) if self.negative_geometry else None,'positiveBodyAlignmentRmse':getattr(self,'alignment_rmse',None),'negativeAlignedBox':getattr(self,'negative_aligned_box',None),'contrastSamples':len(getattr(self,'class_indices',[])),'contextPad':getattr(self,'pad',None),'negativeExclusiveSamples':int(np.count_nonzero(getattr(self,'negative_exclusive',[]))),'positiveExclusiveSamples':int(np.count_nonzero(getattr(self,'positive_exclusive',[])))}
    def check(self,rgb,x,y):
        w,h=self.w,self.h;box=(x,y,x+w,y+h);point=(x+self.px,y+self.py);row={'box':box,'point':point,'passed':False}
        err=rmse_at(rgb,self.template,self.mask,x,y);row['positiveMaskRmse']=round(err,5) if math.isfinite(err) else None
        if err>self.p.max_class_rmse:row['reason']='positive_mask_mismatch';return row
        ctx=extract(rgb,x,y,w,h,self.pad)
        if ctx is None:row['reason']='current_context_outside_surface';return row
        current=ctx.reshape(-1,3).astype(np.float32);p=self.pos_context.reshape(-1,3).astype(np.float32)
        cv,_=context_coordinates(rgb,x,y,w,h,self.pad);cv=cv.reshape(-1);valid_context=cv&self.context_mask
        if not np.all(cv[self.class_indices]):row['reason']='class_discriminating_region_not_fully_visible';return row
        cerror=float(np.sqrt(np.mean((current[valid_context]-p[valid_context])**2)));row['positiveContextRmse']=round(cerror,5)
        if cerror>self.p.max_context_rgb_rmse:row['reason']='positive_context_mismatch';return row
        a=current[self.class_indices];ep=np.sqrt(np.mean((a-self.positive_values)**2,axis=1));en=np.sqrt(np.mean((a-self.negative_values)**2,axis=1));votes=float(np.mean(ep+self.p.contrast_vote_margin<=en));row.update(positiveContrastVoteFraction=round(votes,6),positiveContrastMedianRmse=round(float(np.median(ep)),5),negativeContrastMedianRmse=round(float(np.median(en)),5))
        negmatch=float(np.mean((en[self.negative_exclusive]+self.p.contrast_vote_margin<=ep[self.negative_exclusive]) & (en[self.negative_exclusive]<=self.p.max_contrast_positive_median_rmse))) if np.any(self.negative_exclusive) else 0.
        row['negativeExclusiveMatchFraction']=round(negmatch,6)
        if votes<self.p.required_contrast_vote_fraction or np.median(ep)>self.p.max_contrast_positive_median_rmse or negmatch>self.p.max_negative_match_fraction:row['reason']='forbidden_or_indeterminate_class_contrast';return row
        cert=self.ref_tracker.certificate(rgb,box);row['certificate']=cert
        if not cert['passed'] or cert['visibleVoteFraction']<self.p.min_certificate_visible_vote or cert['totalVoteFraction']<self.p.min_certificate_total_vote:row['reason']='current_relative_foreground_uncertain';return row
        row.update(passed=True,reason='new_current_positive_and_negative_class_proof');return row
    def locate(self,rgb,arena=ARENA,deadline_ns=None):
        if not self.ready or rgb.dtype!=np.uint8 or rgb.shape!=(675,960,3):return [],[]
        a,b,c,d=arena;ds=self.p.sample_downscale;roi=rgb[b:d,a:c];small=cv2.resize(roi,(roi.shape[1]//ds,roi.shape[0]//ds),interpolation=cv2.INTER_AREA);res=prep_match(small,self.small_template,self.small_mask)
        if res is None:return [],[]
        allowed=[];rows=[];w,h=self.w,self.h;sy=max(2,h//(2*ds));sx=max(2,w//(2*ds));rr=self.p.refine_radius
        for _ in range(self.p.max_candidates):
            if deadline_ns is not None and time.perf_counter_ns()>=deadline_ns:break
            v,_,loc,_=cv2.minMaxLoc(res)
            if not math.isfinite(v):break
            xx,yy=loc;x0=a+xx*ds;y0=b+yy*ds;lx=max(a,x0-rr);ly=max(b,y0-rr);ux=min(c-w,x0+rr);uy=min(d-h,y0+rr)
            res[max(0,yy-sy):min(res.shape[0],yy+sy+1),max(0,xx-sx):min(res.shape[1],xx+sx+1)]=np.inf
            if ux<lx or uy<ly:continue
            match=prep_match(rgb[ly:uy+h,lx:ux+w],self.template,self.mask)
            if match is None:continue
            _,_,p,_=cv2.minMaxLoc(match);x,y=lx+p[0],ly+p[1]
            if any(iou((x,y,x+w,y+h),q['box'])>.45 for q in rows):continue
            row=self.check(rgb,x,y);rows.append(row)
            if row['passed']:allowed.append(row)
        if deadline_ns is not None and time.perf_counter_ns()>=deadline_ns:return [],rows
        return allowed,rows
    def new_instance(self,rgb,row,obs_ms):
        if not row.get('passed'):return None
        # The captured *current* patch/mask receives a fresh specific-instance
        # lease; no prior identity can be silently rebound or extended.
        geom=Geometry(tuple(map(float,row['box'])),self.mask.copy()*255,1.,'current_contrastive_class_instance',1,None,{})
        tr=ForegroundRoiTracker(rgb,geom,obs_ms)
        return None if tr.closed else tr
