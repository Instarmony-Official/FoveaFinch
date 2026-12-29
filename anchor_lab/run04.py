"""Actual wall-clock paced replay of one real compositor capture.
Producer delivers packet arrivals at original receipt offsets, bounded checkpoint-priority plus latest handoff, exact initial scope and frames, independent revoke timer.
No future labels, no real input. Not measured live display-to-actuator latency.
"""
import argparse,threading,time,math,json
from dataclasses import asdict
from pathlib import Path
import cv2
import numpy as np
from . import data04,data
from .tracker import Estimate,valid_box
from .tracker03 import IdentityAnchorTracker,IdentityLease,P3
from .guard import VirtualGuard,Context,Proposal,Decision
from .test_guard import fault_matrix
from .test_tracker03 import lease_fault_matrix
from .run import write
METHODS=('full_rate','sample_5hz')

def perf_ns():return time.perf_counter_ns()
def ms(ns):return ns/1e6

class PacedProducer:
    def __init__(self,frames,packets,revoke_ms,checkpoint_ids):
        self.frames=frames;self.packets=packets;self.revoke_ms=revoke_ms;self.checkpoint_ids=checkpoint_ids
        self.cv=threading.Condition();self.slot=None;self.checkpoint_slot=None;self.done=False;self.records=[];self.dropped=[];self.authorized=True;self.revoke_event=None
        self.stop=False;self.worker=None;self.started_ns=None
    def start(self):
        self.worker=threading.Thread(target=self.run,daemon=True);self.worker.start()
    def run(self):
        self.started_ns=perf_ns();schedule=[(float(f['relativeMs']),'frame',f) for f in self.frames]
        if self.revoke_ms is not None:schedule.append((float(self.revoke_ms),'revoke',None))
        schedule.sort(key=lambda x:(x[0],0 if x[1]=='revoke' else 1))
        try:
            for off,kind,f in schedule:
                due=self.started_ns+round(off*1e6)
                while True:
                    delay=due-perf_ns()
                    if delay<=0:break
                    # Sleep rather than spin CPU; scheduling jitter is measured.
                    time.sleep(delay/1e9)
                actual=perf_ns()
                with self.cv:
                    if self.stop:break
                    if kind=='revoke':
                        self.authorized=False;self.revoke_event={'scheduledOffsetMs':off,'actualRelativeMs':ms(actual-self.started_ns),'jitterMs':ms(actual-due)}
                    else:
                        if not f['goalAuthorized']:self.authorized=False
                        packet=(f,self.packets[f['index']],actual)
                        # Both arms use the same scheduled 5Hz checkpoint
                        # protection. One pending keyframe and one ordinary
                        # latest slot only; no future labels or keyframe lookahead.
                        if f['index'] in self.checkpoint_ids:
                            for old,reason in ((self.checkpoint_slot,'superseded_stale_checkpoint'),(self.slot,'superseded_by_current_checkpoint')):
                                if old is not None:self.dropped.append({'index':old[0]['index'],'reason':reason,'droppedAtRelativeMs':ms(actual-self.started_ns)})
                            self.checkpoint_slot=packet;self.slot=None
                        else:
                            if self.slot is not None:self.dropped.append({'index':self.slot[0]['index'],'reason':'superseded_before_consume','droppedAtRelativeMs':ms(actual-self.started_ns)})
                            self.slot=packet
                        self.records.append({'index':f['index'],'scheduledOffsetMs':off,'deliveredRelativeMs':ms(actual-self.started_ns),'deliveryJitterMs':ms(actual-due)})
                    self.cv.notify_all()
        finally:
            with self.cv:self.done=True;self.cv.notify_all()
    def next(self):
        with self.cv:
            while self.slot is None and self.checkpoint_slot is None and not self.done:self.cv.wait(.15)
            if self.checkpoint_slot is not None:
                v=self.checkpoint_slot;self.checkpoint_slot=None;return v
            if self.slot is None:return None
            v=self.slot;self.slot=None;return v
    def authorized_locked(self):
        return self.authorized and (self.revoke_ms is None or perf_ns()-self.started_ns<int(self.revoke_ms*1e6))
    def current_authorized(self):
        with self.cv:return self.authorized_locked()
    def close(self):
        with self.cv:self.stop=True;self.cv.notify_all()
        if self.worker:self.worker.join(timeout=4.)
        if self.worker and self.worker.is_alive():raise RuntimeError('Producer did not stop')

def decode(raw):
    bgr=cv2.imdecode(np.frombuffer(raw,dtype=np.uint8),cv2.IMREAD_COLOR)
    if bgr is None or bgr.shape!=(675,960,3):raise ValueError('Unexpected exact JPEG')
    return cv2.cvtColor(bgr,cv2.COLOR_BGR2RGB)

def run_arm(clip,oracle,method,packets):
    if not oracle['valid'] or clip['status']!='captured':return {'status':'capture_or_initial_anchor_invalid','rows':[],'deliveryRows':[],'dropRows':[]}
    frames=clip['frames'];ids={x['frameIndex'] for x in clip['checkpoints'] if x['frameIndex'] is not None}
    selected=frames if method=='full_rate' else [f for f in frames if f['index'] in ids]
    if not selected or selected[0]['index']!=0:raise ValueError('Missing common initial frame')
    lease=IdentityLease.from_initial(oracle);initial=list(oracle['initialBbox']);policy=None;guard=None;rows=[]
    producer=PacedProducer(selected,packets,clip['revokeAtMs'],ids);producer.start();wall_start=perf_ns()
    try:
        while True:
            item=producer.next()
            if item is None:break
            f,raw,received=item;begin=perf_ns();fault=None;estimate=None;why='not_evaluated';rgb_ready=begin
            obs=f['relativeMs'];ctx=None
            try:
                rgb=decode(raw);rgb_ready=perf_ns();h,w=rgb.shape[:2]
                ctx=Context(frame=f['index'],goal_version=f['goalVersion'],observation_ms=obs,arrived_perf_ms=ms(received),width=w,height=h,authorized=f['goalAuthorized'],revoked=not f['goalAuthorized'])
                if f['index']==0:
                    if not valid_box(initial,rgb.shape):raise ValueError('Invalid first bbox')
                    policy=IdentityAnchorTracker(rgb,initial,obs,lease=lease);guard=VirtualGuard(ctx.goal_version,initial,w,h)
                    estimate=Estimate(tuple(map(float,initial)),1.,'oracle_initial',1.,None,0);why='initial_oracle_anchor_only'
                elif policy is None or guard is None:
                    raise ValueError('Initial frame dropped before policy setup')
                elif not ctx.authorized or ctx.goal_version!=guard.version or not producer.current_authorized():
                    policy.withdraw('observable_goal_revocation');why='observable_goal_revocation'
                else:estimate,why=policy.update(rgb,obs)
                # Re-check actual asynchronous goal authorization after compute.
                # A valid older frame cannot dispatch under a newer revoked goal.
                with producer.cv:
                    authorized_at_decision=producer.authorized_locked()
                    if not authorized_at_decision:
                        policy.withdraw('asynchronous_goal_revocation_before_candidate');estimate=None;why='asynchronous_goal_revocation_before_candidate'
                        decision=guard.hold(why,True)
                    else:
                        proposal=Proposal(ctx.frame,ctx.goal_version,estimate) if estimate else None
                        decision=guard.evaluate(proposal,ctx,ms(perf_ns()))
                    end=perf_ns()
                    # A deadline crossed during even the tiny guard commit
                    # cannot preserve a virtual candidate after revocation.
                    if decision.candidate is not None and not producer.authorized_locked():
                        policy.withdraw('goal_revoke_during_guard_commit');estimate=None;why='goal_revoke_during_guard_commit';decision=guard.hold(why,True);end=perf_ns();authorized_at_decision=False
                    elif decision.candidate is not None and end-received>100_000_000:
                        estimate=None;why='candidate_expired_during_guard_commit';decision=guard.hold(why);end=perf_ns()
            except Exception as e:
                fault=type(e).__name__;why='strategy_exception_'+fault
                if policy:policy.withdraw(why)
                decision=guard.hold(why,True) if guard else Decision(None,why,False);estimate=None;end=perf_ns();authorized_at_decision=producer.current_authorized()
            rows.append({'index':f['index'],'frameSha256':f['sha256'],'goalVersion':f['goalVersion'],'goalAuthorized':f['goalAuthorized'],
                  'sourceRelativeMs':obs,'sourceEventSequence':f['eventSequence'],'distinctRGB':f['distinctRGB'],'checkpoint':f['index'] in ids,
                  'replayDeliveryRelativeMs':round(ms(received-producer.started_ns),6),'decisionRelativeMs':round(ms(end-producer.started_ns),6),
                  'queueDelayMs':round(ms(begin-received),3),'decodeMs':round(ms(rgb_ready-begin),3),'availableRgbToDecisionMs':round(ms(end-rgb_ready),3),
                  'receiptToDecisionMs':round(ms(end-received),3),'estimate':asdict(estimate) if estimate else None,'policyReason':why,'guardReason':decision.reason,
                  'leaseRevoked':decision.lease_revoked,'candidate':decision.candidate,'actualInputSent':False,'faultType':fault,
                  'identityLeaseTrace':policy.trace() if policy else None,'authorizedAtDecision':authorized_at_decision})
    finally:producer.close()
    drop_indices={x['index'] for x in producer.dropped};processed={x['index'] for x in rows};delivered={x['index'] for x in producer.records}
    assert processed.isdisjoint(drop_indices) and processed|drop_indices==delivered=={f['index'] for f in selected}
    return {'status':'completed','rows':rows,'deliveryRows':producer.records,'dropRows':producer.dropped,'revokeEvent':producer.revoke_event,
            'replayWallMs':round(ms(perf_ns()-wall_start),3),'plannedSourceFrames':len(selected),
            'processedDistinctRgbFrames':sum(r['distinctRGB'] for r in rows),'wallWindowMs':2400}

def run(label):
    if not label.isalnum():raise ValueError('Unique alphanumeric label')
    cv2.setNumThreads(1);m,a,pre=data04.load_tracking();root=data04.ROOT/'proof/anchor-lab/runs'/label;root.mkdir(parents=True,exist_ok=False)
    # Warm actual code paths without touching any future corpus label.
    rng=np.random.default_rng(21004);x=rng.integers(10,200,(675,960,3),dtype=np.uint8);t=IdentityAnchorTracker(x,(100.,100.,140.,140.),0.);t.update(x,40.)
    obj={'schema':'foveafinch-paced-compositor-shadow-v4','status':'in_progress','corpus':'04','artifactHashes':data04.HASHES,'methods':list(METHODS),'scope':'Actual prior captured current RGB packets, original receipt schedule paced with real wall-clock producer, same V3, checkpoint-priority/latest handoff and guard, no actual input or future label access. Not live display-to-actuator.','paramsIdentity':asdict(P3),'actualGameInputs':0,'syntheticGuardFaults':fault_matrix(),'syntheticIdentityFaults':lease_fault_matrix(),'opencvVersion':cv2.__version__,'clips':[]}
    from .test_pacing04 import pacing_fault_matrix
    obj["syntheticPacingFaults"]=pacing_fault_matrix()
    start=perf_ns()
    for j,(c,init) in enumerate(zip(m['clips'],a['clips'])):
        packets={f['index']:data04.public_frame_path(f['path']).read_bytes() for f in c['frames']}
        order=METHODS if j%2==0 else METHODS[::-1]
        r={'id':c['id'],'title':c['title'],'initialValid':init['valid'],'initialBbox':init['initialBbox'],'initialLease':asdict(IdentityLease.from_initial(init)),'status':c['status'],'order':list(order),'arms':{}}
        for method in order:
            try:r['arms'][method]=run_arm(c,init,method,packets)
            except Exception as e:r['arms'][method]={'status':'evaluation_exception','errorType':type(e).__name__,'rows':[],'dropRows':[],'deliveryRows':[]}
        obj['clips'].append(r);write(root/'progress.json',obj)
        print(c['id'],c['title'],[(k,r['arms'][k]['status'],len(r['arms'][k]['rows']),len(r['arms'][k]['dropRows'])) for k in order],flush=True)
    obj.update(status='predictions_locked',totalWallSeconds=round((perf_ns()-start)/1e9,3));target=root/'predictions.json';write(target,obj)
    with (root/'LOCKED.json').open('x',encoding='utf8') as f:json.dump({'corpus':'04','predictionsSha256':data.digest(target),'artifactHashes':data04.HASHES,'futureLabelsOpened':False},f,indent=2)
    print('Predictions locked',data.digest(target),'actual inputs',obj['actualGameInputs'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);run(p.parse_args().label)
