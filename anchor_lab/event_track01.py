"""Current per-instance continuation from a verified, current semantic proposal.
Experimental offline event diagnostic. No real input, no hidden state. No clock
or authority extension, no old-identity rebind, and no class activation by motion.
"""
from dataclasses import dataclass,field,asdict
import time,base64,hashlib,math
import cv2,numpy as np
from .geometry05 import Geometry,propose,iou
from .tracker import valid_box
from .roi06 import ForegroundRoiTracker
from .tracker import Estimate
from .guard import VirtualGuard,Context,Proposal
from .vision_tower01 import square_crop
from .vision_heads01 import permit_score
from .vision_candidates01 import ARENA
from .event_discovery01 import EP

def now():return time.perf_counter_ns()
def ms(ns):return ns/1e6

def patch(rgb,box):return square_crop(rgb,box,side=EP.current_context_side).astype(np.float32)
def patch_drift(origin,current):
 d=current-origin;shift=np.median(d.reshape(-1,3),axis=0);return float(np.sqrt(np.mean((d-shift)**2)))

def geom_for(rgb,c):
    if not isinstance(c,dict) or not valid_box(c.get('box'),rgb.shape):return None,'invalid_proposal_geometry'
    if c.get('candidateTouchesLocalRegionBoundary'):return None,'local_current_region_clipped_unknown_extent'
    x,y,r,b=map(int,c['box'])
    if c.get('maskPngBase64'):
        try:
            raw=base64.b64decode(c['maskPngBase64'],validate=True)
            if hashlib.sha256(raw).hexdigest()!=c.get('maskSha256'):return None,'mask_hash_invalid'
            m=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_GRAYSCALE)
            if m is None or m.shape!=(b-y,r-x):return None,'mask_shape_invalid'
        except (ValueError,TypeError,cv2.error):return None,'malformed_mask'
        g=Geometry(tuple(map(float,c['box'])),m,1.,str(c.get('source','bounded_current_mask')),1,None,{})
    else:
        g,_=propose(rgb,c.get('point'))
        if g is None or iou(g.box,c['box'])<.25:return None,'motion_without_consistent_current_geometry'
    return g,'current_region_geometry'

def complete(tr,box,visible=1.):
    a,b,c,d=ARENA;p=EP.completeness_edge_px;x,y,r,bt=box
    cert=tr.last_certificate or {};state=tr.edge_state
    return bool(not tr.closed and visible>=EP.min_full_visible_fraction and a+p<x and b+p<y and r<c-p and bt<d-p and state not in ('retired','initially_clipped_unknown_extent','clipped_outward','edge_reversal_confirmation') and cert.get('passed') and cert.get('visibleVoteFraction',0)>=EP.min_current_foreground_vote and cert.get('totalVoteFraction',0)>=EP.min_current_foreground_vote)

@dataclass
class Observation:
    index:int
    obs_ms:float
    receipt_ns:int
    rgb:np.ndarray
    goal_version:int
    authorized:bool

@dataclass
class Track:
    id:int
    origin_index:int
    origin_receipt_ns:int
    origin_goal_version:int
    job_id:int
    tracker:object
    reference_patch:np.ndarray
    guard:object
    estimate:object
    current_index:int
    class_score:float
    class_threshold:float
    admitted_ns:int=0
    retired:bool=False
    reason:str='new_current_instance'
    def withdraw(self,reason):
        if not self.retired:
            self.retired=True;self.reason=reason;self.tracker.withdraw(reason);self.guard.hold(reason,True);self.estimate=None
    def advance(self,o,deadline_ns):
        if self.retired:return False,self.reason
        if not o.authorized or o.goal_version!=self.origin_goal_version:self.withdraw('authority_version_revoked');return False,self.reason
        if o.index<=self.current_index or o.obs_ms-self.tracker.last_observation_ms>EP.max_replay_observation_gap_ms:self.withdraw('current_visual_continuity_gap_or_repeat');return False,self.reason
        if now()>=deadline_ns:self.withdraw('current_instance_deadline');return False,self.reason
        e,why=self.tracker.update(o.rgb,o.obs_ms,deadline_ns=deadline_ns)
        self.current_index=o.index
        if e is None:self.withdraw('current_roi_'+why);return False,self.reason
        if not complete(self.tracker,e.full_box,e.visible_fraction):self.withdraw('current_incomplete_or_indistinct_instance');return False,self.reason
        drift=patch_drift(self.reference_patch,patch(o.rgb,e.full_box))
        if not math.isfinite(drift) or drift>EP.current_context_rmse_max:self.withdraw('current_class_context_changed_needs_new_authorization');return False,self.reason
        if now()>=deadline_ns:self.withdraw('current_geometry_deadline');return False,self.reason
        self.estimate=e;self.reason='continuously_visible_complete_current_instance';return True,self.reason

def bind_candidate(row,score,threshold,job_id,start,current,history,track_id):
    """No delayed result accepted beyond its ORIGINAL receipt TTL. Replay actual
    consumed intermediate RGB observations; no interpolation or tracker resurrection.
    """
    limit=start.receipt_ns+int(EP.max_unverified_source_age_ms*1e6)
    if not permit_score(score,threshold):return None,'class_score_not_independently_verified'
    if not start.authorized or not current.authorized or start.goal_version!=current.goal_version:return None,'job_authority_version_invalid'
    if not 0<=now()-start.receipt_ns<=int(EP.max_unverified_source_age_ms*1e6):return None,'original_semantic_observation_expired'
    if current.index<start.index:return None,'future_or_wrong_source'
    observed=[o for o in history if start.index<=o.index<=current.index]
    if not observed or observed[0].index!=start.index or observed[-1].index!=current.index:return None,'actual_continuity_history_missing'
    if any(b.index<=a.index or not 0<b.obs_ms-a.obs_ms<=EP.max_replay_observation_gap_ms for a,b in zip(observed,observed[1:])):return None,'observable_continuity_gap'
    try:
        g,why=geom_for(start.rgb,row)
        if g is None:return None,why
        tr=ForegroundRoiTracker(start.rgb,g,start.obs_ms)
        if not complete(tr,tr.full):return None,'initial_not_complete_distinct_current_foreground'
        est=Estimate(tuple(map(float,g.box)),1.,'new_class_verified_same_instance',1.,None,0);guard=VirtualGuard(start.goal_version,g.box,960,675)
        t=Track(track_id,start.index,start.receipt_ns,start.goal_version,job_id,tr,patch(start.rgb,g.box),guard,est,start.index,score,threshold)
        for o in observed[1:]:
            good,why=t.advance(o,limit)
            if not good:return None,'actual_continuity_replay_'+why
        if now()>limit:return None,'original_semantic_ttl_expires_after_continuity'
        t.admitted_ns=now();return t,'new_explicit_scope_current_same_instance'
    except (ValueError,TypeError,KeyError,cv2.error) as e:return None,'local_current_geometry_exception_'+type(e).__name__

def actual_virtual_commit(t,o,producer,job_pending,phase):
    """Real current context and latest-arrival check under producer lock.
    Actual pointer simulation only, every candidate logged on a fixed opportunity.
    """
    if t.retired or t.estimate is None or t.current_index!=o.index:return None,'no_verified_current_instance'
    with producer.cv:
        if not producer.authorized_locked():t.withdraw('goal_revoke_before_actual_commit');return None,'goal_revoke_before_actual_commit'
        if not producer.records or producer.records[-1]['index']!=o.index:return None,'superseded_current_frame_before_commit'
        if not 0<=now()-o.receipt_ns<=100_000_000:return None,'current_action_decision_expired'
        ctx=Context(o.index,o.goal_version,o.obs_ms,o.receipt_ns/1e6,960,675,authorized=o.authorized,revoked=not o.authorized)
        d=t.guard.evaluate(Proposal(o.index,o.goal_version,t.estimate),ctx,now()/1e6)
        if not d.candidate:return None,d.reason
        end=now()
        if not producer.authorized_locked() or end-o.receipt_ns>100_000_000:
            t.guard.hold('scope_or_ttl_changed_before_commit');return None,'scope_or_ttl_changed_before_commit'
        a,b,c,bt=ARENA;x,y=d.candidate['anchorPoint']
        if not (a<=x<c and b<=y<bt):return None,'outside_visible_arena'
        return {'trackId':t.id,'jobId':t.job_id,'semanticOriginIndex':t.origin_index,'semanticOriginGoalVersion':t.origin_goal_version,'currentFrameIndex':o.index,'currentGoalVersion':o.goal_version,'admittedRelativeMs':ms(t.admitted_ns-producer.started_ns),'semanticAgeAtAdmissionMs':ms(t.admitted_ns-t.origin_receipt_ns),'decisionRelativeMs':ms(end-producer.started_ns),'actualReceiptToCommitMs':ms(end-o.receipt_ns),'actualSourceAgeMs':ms(end-t.origin_receipt_ns),'classScore':round(t.class_score,7),'classThreshold':round(t.class_threshold,7),'identityTrace':t.tracker.trace(),'candidate':d.candidate,'jobPendingAtCandidate':bool(job_pending),'phase':phase,'actualInputSent':False},'current_scope_virtual_commit'
