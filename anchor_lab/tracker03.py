"""V3 typed visual identity leases. No class inference or access to hidden state.

A same-instance lease can lose evidence, but appearance alone cannot silently
mint a second instance. A separately explicit class-any lease permits a new,
uniquely verified visible appearance match; this is not arbitrary semantic
classification. All outputs are current-frame estimates, never input events.
"""
from dataclasses import dataclass
import math
import cv2
import numpy as np
from .tracker import center,wh
from .tracker02 import (PartialAnchorTracker,PartialEstimate,PartialParams,P2,
                        same_visual_location,box_iou)

@dataclass(frozen=True)
class IdentityLease:
    mode:str='same_instance'
    authorization_phrase:str='Continue following this exact original visible instance.'
    target_description:str='The initial visible anchor.'
    def __post_init__(self):
        if self.mode not in ('same_instance','class_any'):
            raise ValueError('Unknown identity scope')
        if any(not isinstance(s,str) or not 1<=len(s.strip())<=2000 for s in (self.authorization_phrase,self.target_description)):
            raise ValueError('Explicit visible lease evidence required')
        if self.mode=='class_any' and (self.authorization_phrase==IdentityLease.__dataclass_fields__['authorization_phrase'].default or
                                       self.target_description==IdentityLease.__dataclass_fields__['target_description'].default):
            raise ValueError('Class replacement requires explicit authorization and class description')
    @classmethod
    def from_initial(cls,obj):
        # Widening must be a typed, initial authorized contract, not text guessed
        # by visual matching. Unknown/missing class scope cannot fall back open.
        return cls(obj.get('leaseMode','same_instance'),obj.get('authorizationPhrase',cls.__dataclass_fields__['authorization_phrase'].default),
                   obj.get('targetDescription',cls.__dataclass_fields__['target_description'].default))

@dataclass(frozen=True)
class IdentityParams:
    partial:PartialParams=P2
    minimum_motion_px:float=4.
    stationary_diag_fraction:float=.12
    discontinuity_diag_fraction:float=.80
    continuity_min_speed_ratio:float=.30
    continuity_max_speed_ratio:float=3.0
    consecutive_direction_cosine:float=.20
    maximum_short_gap_intervals:float=3.1
    short_gap_residual_diag_fraction:float=.65
    short_gap_residual_motion_fraction:float=.52
    class_candidate_max_step_px:float=340.

P3=IdentityParams()

@dataclass(frozen=True)
class IdentityEstimate(PartialEstimate):
    lease_mode:str='same_instance'
    identity_generation:int=0
    identity_evidence:str='current_continuity'

class IdentityAnchorTracker(PartialAnchorTracker):
    def __init__(self,rgb,bbox,observation_ms,lease=None,params=P3):
        super().__init__(rgb,bbox,observation_ms,params.partial)
        self.p3=params;self.lease=lease if lease is not None else IdentityLease()
        if not isinstance(self.lease,IdentityLease):raise ValueError('Typed identity lease required')
        self.track=[(float(observation_ms),np.array(center(bbox),dtype=float))]
        self.generation=0;self.lifecycle='tracking';self.class_pending=None
        self.evidence='initial_anchor';self._reliable_flow=False;self._proved_jump=None

    def trace(self):
        return {'leaseMode':self.lease.mode,'generation':self.generation,'state':self.lifecycle,
                'evidence':self.evidence,'acceptedSamples':len(self.track),'closed':self.closed}

    def withdraw(self,reason):
        super().withdraw(reason);self.lifecycle='closed';self.evidence=reason
        self.class_pending=None;self._proved_jump=None

    def diag(self):return math.hypot(*wh(self.full_box))
    def stationary_level(self):return max(self.p3.minimum_motion_px,self.p3.stationary_diag_fraction*self.diag())
    def far_level(self):return max(18.,self.p3.discontinuity_diag_fraction*self.diag())
    def last_velocity(self):
        if len(self.track)<2:return None,None,None
        t1,c1=self.track[-1];t0,c0=self.track[-2];dt=t1-t0
        if dt<=0:return None,None,None
        return (c1-c0)/dt,dt,float(np.linalg.norm(c1-c0))
    def known_stationary(self):
        # One stationary observation interval is enough to demand stronger
        # evidence for a discontinuous far jump; contiguous local motion still
        # remains allowed.
        v,dt,step=self.last_velocity()
        return v is not None and step<=self.stationary_level()
    def end_instance(self,ts,reason):
        self.ts=ts;self.withdraw(reason);return None,self.reason
    def hold(self,ts,reason,*,retain_jump=False,retain_local=False):
        self.lifecycle='class_waiting' if self.lease.mode=='class_any' else ('pending_motion' if retain_jump else 'identity_uncertain')
        self.evidence=reason
        return super().make_hold(ts,reason,retain_jump=retain_jump,retain_local=retain_local)
    # V2 geometric update calls this method; preserve the distinct lease state.
    def make_hold(self,ts,reason,retain_jump=False,retain_local=False):
        return self.hold(ts,reason,retain_jump=retain_jump,retain_local=retain_local)

    def similar_velocity(self,a,b):
        na=float(np.linalg.norm(a));nb=float(np.linalg.norm(b))
        if min(na,nb)<1e-9:return False
        ratio=nb/na
        return (self.p3.continuity_min_speed_ratio<=ratio<=self.p3.continuity_max_speed_ratio and
                float(np.dot(a,b)/(na*nb))>=self.p3.consecutive_direction_cosine)

    def continuation_after_gap(self,point,ts):
        vel,prior_dt,prior_step=self.last_velocity()
        if vel is None or prior_step<=self.stationary_level():return False
        last_t,last_c=self.track[-1];dt=ts-last_t
        if not 0<dt<=min(self.p.max_reacquisition_gap_ms,self.p3.maximum_short_gap_intervals*prior_dt):return False
        step=np.asarray(point,dtype=float)-last_c
        if not self.similar_velocity(vel,step/dt):return False
        expected=last_c+vel*dt
        tolerance=max(12.,self.p3.short_gap_residual_diag_fraction*self.diag()+
                       self.p3.short_gap_residual_motion_fraction*float(np.linalg.norm(vel))*dt)
        return float(np.linalg.norm(np.asarray(point)-expected))<=tolerance

    def append_track(self,ts,point):
        q=(float(ts),np.asarray(point,dtype=float))
        if self.track and q[0]<=self.track[-1][0]:return
        self.track.append(q);self.track=self.track[-4:]

    def accept(self,rgb,gray,ts,row,source,points,other=None,broader=False):
        point=center(row['full']);last=center(self.full_box)
        flow_link=bool(row.get('near_flow',False) and self._reliable_flow and points>=5)
        if self.lease.mode=='same_instance':
            if broader:
                if self._proved_jump is None:return self.end_instance(ts,'unproved_broad_instance_rebind')
            elif self.lost:
                # No bridge through full appearance loss solely on a stationary
                # or never-established path. Moving targets may resume only
                # within the measured short-horizon kinematic corridor.
                if not self.continuation_after_gap(point,ts):
                    if self.known_stationary() or len(self.track)<2:
                        return self.end_instance(ts,'instance_evidence_broken_after_stationary_or_unknown_gap')
                    return self.hold(ts,'unverified_local_identity_gap')
            elif (self.known_stationary() and np.linalg.norm(point-last)>self.far_level() and
                  (not flow_link or box_iou(self.full_box,row['full'])<.15)):
                # An optical-flow correspondence can align a pixel-identical
                # copy after a disjoint jump. It is not an instance certificate.
                return self.end_instance(ts,'stationary_instance_discontinuous_local_change')
        prior_lost=self.lost;proof=self._proved_jump
        broad=bool(broader and proof is not None)
        if broad:self.append_track(proof['ts'],center(proof['box']))
        self.append_track(ts,point)
        estimate,why=super().accept(rgb,gray,ts,row,source,points,other,broader)
        # Exact last two accepted observations (or one pending proved visual
        # observation) guide subsequent evidence. No unseen frame interpolation.
        vel,_,_=self.last_velocity()
        if vel is not None:self.vel=np.asarray(.65*vel+.35*self.vel,dtype=np.float32)
        if self.lease.mode=='same_instance':
            evidence='continuous_observed_motion' if broad else ('bounded_short_motion_gap' if prior_lost else ('local_flow_link' if flow_link else 'local_visible_continuity'))
        else:
            evidence='explicit_class_replacement_confirmed' if broader else 'class_current_visible_match'
        self._proved_jump=None;self.lifecycle='tracking';self.evidence=evidence
        return IdentityEstimate(estimate.box,estimate.confidence,estimate.source,estimate.appearance,
            estimate.alternative_score,estimate.flow_points,estimate.full_box,estimate.visible_fraction,
            estimate.initially_unique,estimate.broader_reacquisition,self.lease.mode,self.generation,evidence),why

    def broad_recovery(self,rgb,gray,ts,pred,elapsed,edge_risk,points):
        # Instance continuity is the default. No hidden object IDs, task rules
        # or class names decide the trajectory; only trusted pixels and times.
        if not self.initially_unique or self.ever_similar or edge_risk:
            if self.known_stationary():return self.end_instance(ts,'stationary_instance_no_unique_continuity')
            return self.hold(ts,'identity_not_unique_or_recent_edge_exit')
        candidates=self.coarse_global(rgb)
        if not candidates:
            if self.known_stationary() or len(self.track)<2:
                return self.end_instance(ts,'instance_disappeared_without_motion_bridge')
            return self.hold(ts,'no_broad_appearance_match')
        best=candidates[0]
        alt=next((r for r in candidates[1:] if not same_visual_location(r['visible'],best['visible'])),None)
        if alt is not None and alt['appearance']>=self.p2.similar_mark_min:self.ever_similar=True
        if (best['appearance']<self.p2.broad_match_min or best['original']<self.p2.broad_original_min or
            (alt is not None and best['appearance']-alt['appearance']<self.p2.broad_competitor_margin) or self.ever_similar):
            if self.known_stationary():return self.end_instance(ts,'stationary_instance_appearance_lost_or_ambiguous')
            return self.hold(ts,'broad_match_absent_or_ambiguous')
        move=np.asarray(center(best['full']),dtype=float)-self.track[-1][1]
        if self.known_stationary():
            if np.linalg.norm(move)>self.far_level():return self.end_instance(ts,'stationary_far_appearance_is_not_instance_continuity')
            return self.hold(ts,'stationary_global_identity_unverified')
        if self.pending_jump is not None:
            prior=self.pending_jump;first_t=prior['ts'];last_t,last_c=self.track[-1]
            dt1=first_t-last_t;dt2=ts-first_t
            d1=np.asarray(center(prior['box']),dtype=float)-last_c
            d2=np.asarray(center(best['full']),dtype=float)-np.asarray(center(prior['box']),dtype=float)
            # Two visible displacement vectors, not two snapshots of the same
            # far stationary patch. Both intervals are actual observations.
            valid=(first_t==self.ts and dt1>0 and 0<dt2<=self.p.max_observation_gap_ms and
                   dt1<=self.p.max_observation_gap_ms and self.lost==1 and
                   min(np.linalg.norm(d1),np.linalg.norm(d2))>self.stationary_level() and
                   max(np.linalg.norm(d1),np.linalg.norm(d2))<=self.p2.broad_max_step_px and
                   self.similar_velocity(d1/dt1,d2/dt2))
            old_velocity,_,old_step=self.last_velocity()
            if valid and old_velocity is not None and old_step>self.stationary_level():
                valid=self.similar_velocity(old_velocity,d1/dt1)
            if valid:
                self._proved_jump=prior
                return self.accept(rgb,gray,ts,best,'continuous_multiframe_motion_recovery',points,broader=True)
            return self.end_instance(ts,'far_reappearance_has_no_continuous_motion_bridge')
        if self.lost or elapsed>self.p.max_observation_gap_ms:
            # There was a genuine unobserved gap before this first distant
            # patch, so no pair of adjacent displacement vectors proves it.
            return self.hold(ts,'distant_patch_after_evidence_break')
        if np.linalg.norm(move)>self.p2.broad_max_step_px:
            return self.hold(ts,'broad_displacement_beyond_bound')
        if np.linalg.norm(move)<=self.stationary_level():
            return self.hold(ts,'global_patch_without_motion_continuity')
        self.pending_jump={'box':best['full'],'ts':ts}
        return self.hold(ts,'motion_bridge_needs_second_visible_displacement',retain_jump=True)

    def class_update(self,rgb,gray,ts):
        # The contract explicitly authorizes another member of the class, but
        # the only available candidate evidence here is constrained similarity
        # to the initial visible exemplar. No opaque class inference claim.
        self._prepared_templates={};rows=self.coarse_global(rgb)
        if not rows:
            self.class_pending=None;return self.hold(ts,'no_visible_class_exemplar_match')
        best=rows[0];other=next((r for r in rows[1:] if not same_visual_location(r['visible'],best['visible'])),None)
        if best['appearance']<self.p2.broad_match_min or best['original']<self.p2.broad_original_min or (
            other is not None and (other['appearance']>=self.p2.similar_mark_min or best['appearance']-other['appearance']<self.p2.broad_competitor_margin)):
            self.class_pending=None;return self.hold(ts,'class_match_ambiguous_or_weak')
        step=float(np.linalg.norm(center(best['full'])-center(self.full_box)))
        if not self.lost and step<=self.far_level():
            self.class_pending=None;return self.accept(rgb,gray,ts,best,'class_current_appearance',0)
        pending=self.class_pending
        if pending is not None and pending['ts']==self.ts and 0<ts-pending['ts']<=self.p.max_observation_gap_ms and np.linalg.norm(center(best['full'])-center(pending['full']))<=self.p3.class_candidate_max_step_px:
            self.generation+=1;self.class_pending=None
            self.track=[];self.vel=np.zeros(2,dtype=np.float32)
            return self.accept(rgb,gray,ts,best,'class_explicit_reauthorized_appearance',0,broader=True)
        self.class_pending={'full':best['full'],'ts':ts}
        return self.hold(ts,'class_replacement_needs_second_unique_observation')

    def flow_full(self,gray,radius):
        result=super().flow_full(gray,radius)
        self._reliable_flow=result[2];return result
    def update(self,rgb,observation_ms):
        self._reliable_flow=False
        if self.lease.mode=='same_instance':
            result=super().update(rgb,observation_ms)
            if self.closed:self.lifecycle='closed';self.evidence=self.reason
            return result
        if self.closed:return None,self.reason
        if rgb.shape!=self.shape or rgb.dtype!=np.uint8 or not isinstance(observation_ms,(float,int)) or not math.isfinite(observation_ms):
            self.withdraw('bad_class_observation');return None,self.reason
        ts=float(observation_ms);dt=ts-self.ts
        if dt<=0 or dt>self.p.max_observation_gap_ms or ts-self.first_ts>self.p.max_anchor_age_ms:
            self.withdraw('class_observation_gap_or_lease_age');return None,self.reason
        return self.class_update(rgb,cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY),ts)
