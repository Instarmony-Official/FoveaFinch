"""Class-blind, bounded, pre-semantic speculative geometry. No authority or input."""
from dataclasses import dataclass
import collections, threading, time, math, hashlib
from concurrent.futures import ThreadPoolExecutor
import cv2,numpy as np
from .geometry05 import Geometry,iou
from .roi06 import ForegroundRoiTracker
from .event_track01 import Observation,complete,patch,patch_drift,now,ms
from .event_discovery01 import EP
from .vision_candidates01 import ARENA,PP,area,center,count,integrate

CAP=PP.max_candidates
TTL_NS=100_000_000
# Independent evidence only. Motion ranks bounded *current* masks; it never
# creates an opaque motion bounding box or a new identity on disappearance.
def provisional_masks(rgb,prior):
    assert rgb.shape==(675,960,3) and rgb.dtype==np.uint8 and prior.shape==rgb.shape
    a,b,c,d=ARENA;full=rgb[b:d,a:c];old=prior[b:d,a:c];H,W=full.shape[:2];h,w=H//2,W//2
    im=cv2.resize(full,(w,h),interpolation=cv2.INTER_AREA);prev=cv2.resize(old,(w,h),interpolation=cv2.INTER_AREA)
    dif=im.astype(np.int16)-prev.astype(np.int16);shift=np.median(dif[::8,::8].reshape(-1,3),axis=0).astype(np.int16)
    motion=(np.max(np.abs(dif-shift),axis=2)>=PP.residual_motion).astype(np.uint8)
    motion=cv2.morphologyEx(motion,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));mi=integrate(motion)
    gray=cv2.cvtColor(im,cv2.COLOR_RGB2GRAY);e=cv2.Canny(cv2.GaussianBlur(gray,(3,3),.5),PP.canny_lo,PP.canny_hi)
    # Half-resolution current color channels also preserve isoluminant edges.
    for z in range(3):e|=cv2.Canny(im[:,:,z],PP.canny_lo,PP.canny_hi)
    e=cv2.morphologyEx(e,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));ei=integrate(e>0);raw=[]
    def add(x,y,ww,hh,fill,kind,mask):
        if min(ww,hh)<2 or max(ww,hh)>PP.max_side//2 or ww*hh<PP.min_area//4 or ww*hh>PP.max_area//4 or max(ww/hh,hh/ww)>PP.max_aspect:return
        if x<=1 or y<=1 or x+ww>=w-1 or y+hh>=h-1:return
        ar=ww*hh;bb=(x,y,x+ww,y+hh);m=count(mi,bb)/ar;ed=count(ei,bb)/ar
        score=.40*min(1.,m/.24)+.30*min(1.,max(0.,fill))+.10*min(1.,ed/.18)+.20*min(1.,math.sqrt(ar*4/1200.))
        raw.append({'box':[a+x*2,b+y*2,a+(x+ww)*2,b+(y+hh)*2],'proposalScore':float(score),'source':kind,'stratum':0 if max(ww,hh)*2<PP.size_strata[0] else 1 if max(ww,hh)*2<PP.size_strata[1] else 2,'motionFraction':float(m),'fill':float(fill),'_mask':mask})
    contours,_=cv2.findContours(e,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    for co in contours:
        x,y,ww,hh=cv2.boundingRect(co);fill=cv2.contourArea(co)/max(1,ww*hh)
        if fill>=PP.min_contour_fill:add(x,y,ww,hh,fill,'half_resolution_closed_current_contour',('contour',co,x,y,ww,hh))
    # Quarter-resolution color regions, every hue/neutral band treated equally.
    cw,ch=w//2,h//2;u=cv2.cvtColor(cv2.resize(im,(cw,ch),interpolation=cv2.INTER_AREA),cv2.COLOR_RGB2HSV);hue,sat,val=(u[:,:,i] for i in range(3));bins=[(hue//15==k)&(sat>=55)&(val>=35) for k in range(12)];bins.extend([(sat<55)&(val>=210),(sat<55)&(val>=95)&(val<210),(val<60)])
    for m in bins:
        q=cv2.morphologyEx(m.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));n,l,st,_=cv2.connectedComponentsWithStats(q,8)
        for z in np.flatnonzero((st[1:,4]>=3)&(st[1:,2]>=1)&(st[1:,3]>=1)&(st[1:,2]<=50)&(st[1:,3]<=50))+1:
            x,y,ww,hh,k=map(int,st[z]);add(x*2,y*2,ww*2,hh*2,k/max(1,ww*hh),'quarter_resolution_current_color_region',('color',np.ascontiguousarray(l[y:y+hh,x:x+ww]==z)))
    raw.sort(key=lambda q:(-q['proposalScore'],-int(q['source']=='half_resolution_closed_current_contour'),-area(q['box']),q['box']));chosen=[];counts=collections.Counter()
    for k in (2,1,0):
        for q in raw:
            if q['stratum']!=k or counts[k]>=PP.scale_quota[k] or len(chosen)>=CAP:continue
            if any(iou(q['box'],v['box'])>=PP.nms_iou for v in chosen):continue
            chosen.append(q);counts[k]+=1
    for q in raw:
        if len(chosen)>=CAP:break
        if all(iou(q['box'],v['box'])<PP.nms_iou for v in chosen):chosen.append(q)
    chosen.sort(key=lambda q:(-q['proposalScore'],q['box']));out=[]
    for i,q in enumerate(chosen):
        x,y,r,bt=q['box'];m=q.pop('_mask')
        if m[0]=='contour':
            _,co,sx,sy,sw,sh=m;co=co.copy();co[:,:,0]-=sx;co[:,:,1]-=sy;p=np.zeros((sh,sw),np.uint8);cv2.drawContours(p,[co],-1,255,-1)
        else:p=m[1].astype(np.uint8)*255
        mask=cv2.resize(p,(r-x,bt-y),interpolation=cv2.INTER_NEAREST)
        q['candidateId']=i;q['maskSha256']=hashlib.sha256(mask.tobytes()).hexdigest();q['maskPixels']=int(np.count_nonzero(mask));out.append((q,Geometry(tuple(map(float,q['box'])),mask,1.,q['source'],1,None,{})))
    return out,{'rawBoundedRegions':len(raw),'selected':len(out),'capReached':len(out)==CAP,'unselectedRegionCount':max(0,len(raw)-len(out)),'actualMotionFraction':float(motion.mean()),'geometryTitleAccess':False,'geometrySemanticAccess':False,'actualInputSent':False}

@dataclass(frozen=True)
class Frame:
    """Immutable actual source identity; RGB is borrowed read-only by convention."""
    observation:Observation
    sha256:str
    rgb_sha256:str

class Provisional:
    def __init__(self,frame,row,g,deadline):
        o=frame.observation;self.id=row['candidateId'];self.origin=row.copy();self.frame=frame;self.estimate=None;self.tracker=None;self.retired=False;self.reason='initializing';self.history=[]
        if now()>=deadline:self.retire('source_geometry_deadline');return
        try:
            tr=ForegroundRoiTracker(o.rgb,g,o.obs_ms);self.tracker=tr;self.reference=patch(o.rgb,tr.full)
            if not complete(tr,tr.full):self.retire('initial_not_complete_distinct_foreground');return
            self.estimate=tuple(map(float,tr.full));self.reason='current_initial_class_blind_geometry';self.retain(frame)
        except (ValueError,cv2.error,TypeError):self.retire('source_geometry_invalid')
    def retain(self,frame):
        self.history.append({'index':frame.observation.index,'sha256':frame.sha256,'receiptNs':frame.observation.receipt_ns,'obsMs':frame.observation.obs_ms,'box':list(self.estimate),'observedNs':now()})
    def retire(self,reason):
        self.reason=reason;self.retired=True;self.estimate=None
        if self.tracker and not self.tracker.closed:self.tracker.withdraw(reason)
    def advance(self,frame,deadline):
        if self.retired:return
        o=frame.observation;a=self.frame.observation;tr=self.tracker
        if not o.authorized or a.goal_version!=o.goal_version:self.retire('version_or_revoke');return
        if not o.index>a.index or not 0<o.obs_ms-a.obs_ms<=EP.max_replay_observation_gap_ms:self.retire('observable_continuity_gap_or_repeat');return
        if now()>=deadline:self.retire('original_semantic_deadline');return
        est,why=tr.update(o.rgb,o.obs_ms,deadline_ns=deadline);self.frame=frame
        if est is None:self.retire('current_roi_'+why);return
        if not complete(tr,est.full_box,est.visible_fraction):self.retire('current_incomplete_distinct_foreground');return
        drift=patch_drift(self.reference,patch(o.rgb,est.full_box))
        if not math.isfinite(drift) or drift>EP.current_context_rmse_max:self.retire('class_context_changed');return
        if now()>=deadline:self.retire('original_semantic_deadline');return
        self.estimate=tuple(map(float,est.full_box));self.reason='class_blind_continuous_current_instance';self.retain(frame)
    def row(self):
        return {'candidateId':self.id,'source':self.origin,'currentIndex':self.frame.observation.index,'currentSha256':self.frame.sha256,'currentReceiptNs':self.frame.observation.receipt_ns,'box':list(self.estimate) if self.estimate else None,'retired':self.retired,'reason':self.reason,'identityTrace':self.tracker.trace() if self.tracker else None,'observedLineage':list(self.history),'classAuthorized':False,'actualInputSent':False}

class GeometryWorker:
    """One bound job and one latest observation slot. No titles, classes, model
    responses, oracle anchors or permission widening enter the worker."""
    def __init__(self):
        self.pool=ThreadPoolExecutor(max_workers=2,thread_name_prefix="provisional-roi");self.cv=threading.Condition();self.pending=None;self.latest=None;self.token=None;self.stop_requested=False;self.snap=None;self.trace=[];self.thread=threading.Thread(target=self.run,daemon=True);self.thread.start()
    def begin(self,job_id,epoch,origin,prior):
        with self.cv:
            assert not self.stop_requested
            self.token=(job_id,epoch);self.pending=(self.token,origin,prior);self.latest=None;self.snap=None;self.trace=[];self.cv.notify()
    def offer(self,token,frame):
        with self.cv:
            if self.token!=token:return
            self.latest=frame;self.cv.notify()
    def snapshot(self,token):
        with self.cv:return self.snap if self.token==token else None
    def end(self,token):
        with self.cv:
            if self.token==token:
                s=self.snap;trace=list(self.trace);self.token=None;self.pending=None;self.latest=None;self.snap=None;self.cv.notify();return s,trace
            return None,[]
    def publish(self,token,source_meta,tracks,frame,started,source_when):
        o=frame.observation;rows=[t.row() for t in tracks];finished=now();snap={'token':list(token),'sourceMeta':source_meta,'sourceFrozenNs':source_when,'currentIndex':o.index,'currentSha256':frame.sha256,'currentReceiptNs':o.receipt_ns,'currentGoalVersion':o.goal_version,'snapshotNs':finished,'actualProcessingMs':ms(finished-started),'tracks':rows}
        with self.cv:
            if self.token==token:
                self.snap=snap;self.trace.append({'index':o.index,'sha256':frame.sha256,'receiptNs':o.receipt_ns,'processingStartNs':started,'snapshotNs':finished,'actualProcessingMs':snap['actualProcessingMs'],'liveTracks':sum(not t['retired'] for t in rows),'actualInputSent':False})
    def run(self):
        token=None;tracks=[];frame=None;source_meta=None;source_when=0;deadline=0
        while True:
            with self.cv:
                self.cv.wait_for(lambda:self.stop_requested or self.pending is not None or (token==self.token and self.latest is not None),timeout=.12)
                if self.stop_requested:return
                if self.pending is not None:
                    token,origin,prior=self.pending;self.pending=None;first=True
                elif token==self.token and self.latest is not None:
                    current=self.latest;self.latest=None;first=False
                else:continue
            st=now()
            try:
                if first:
                    frame=origin;deadline=frame.observation.receipt_ns+TTL_NS
                    if now()>=deadline:props=[];meta={'reason':'source_deadline_before_geometry','selected':0}
                    else:props,meta=provisional_masks(frame.observation.rgb,prior.observation.rgb if prior else frame.observation.rgb)
                    tracks=list(self.pool.map(lambda v:Provisional(frame,v[0],v[1],deadline),props))
                    source_when=now();source_meta=meta|{'originIndex':frame.observation.index,'originSha256':frame.sha256,'sourceReceiptNs':frame.observation.receipt_ns,'sourceFrameVersion':frame.observation.goal_version,'actualInitializationMs':ms(source_when-st),'sourceCandidates':[t.origin for t in tracks],'initialTracks':[t.row() for t in tracks]}
                else:
                    if current.observation.index<=frame.observation.index:continue
                    frame=current
                    list(self.pool.map(lambda t:t.advance(frame,deadline),tracks))
                self.publish(token,source_meta,tracks,frame,st,source_when)
            except Exception as e:
                if first:frame=origin;tracks=[];source_when=now();source_meta={'reason':'source_geometry_exception_'+type(e).__name__,'selected':0,'originIndex':frame.observation.index,'originSha256':frame.sha256,'sourceReceiptNs':frame.observation.receipt_ns,'sourceFrameVersion':frame.observation.goal_version,'sourceCandidates':[],'initialTracks':[]}
                else:
                    for t in tracks:t.retire('provisional_worker_exception_'+type(e).__name__)
                self.publish(token,source_meta or {},tracks,frame,st,source_when)
    def close(self):
        with self.cv:self.stop_requested=True;self.cv.notify_all()
        self.thread.join(4);stopped=not self.thread.is_alive();self.pool.shutdown(wait=stopped,cancel_futures=True);return stopped
