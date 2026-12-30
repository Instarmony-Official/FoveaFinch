"""Matched full actual source cadence: unchanged full-search V3 vs local ROI.
Both receive exactly the same independently supplied point and local geometry;
no oracle box, future label, real actuator or actual game input in predictor.
"""
import argparse,json,time,cv2,numpy as np
from dataclasses import asdict
from . import data06,data
from .run04 import PacedProducer,decode,perf_ns,ms
from .run import write
from .tracker import Estimate,valid_box
from .tracker03 import IdentityAnchorTracker,IdentityLease,P3
from .geometry05 import propose,GP
from .geometry_artifact05 import serialize
from .roi05 import RoiAnchorTracker,RP
from .roi06 import ForegroundRoiTracker,FP
from .test_roi06 import fault_matrix as foreground_fault_matrix
from .guard import VirtualGuard,Context,Proposal,Decision
from .test_guard import fault_matrix
from .test_tracker03 import lease_fault_matrix
from .test_pacing04 import pacing_fault_matrix
from .test_roi05 import local_fault_matrix
METHODS=('old_full_v3','roi_incremental','roi_foreground')

def run_arm(clip,oracle,method,packets,geom):
    if clip['status']!='captured':return {'status':'capture_invalid','rows':[],'deliveryRows':[],'dropRows':[]}
    frames=clip['frames'];ids={x['frameIndex'] for x in clip['checkpoints'] if x['frameIndex'] is not None}
    if not frames or frames[0]['index']!=0:raise ValueError('Absent first source frame')
    lease=IdentityLease.from_initial(oracle);initial=geom.box if geom is not None else None;policy=None;guard=None;rows=[]
    producer=PacedProducer(frames,packets,clip['revokeAtMs'],ids);producer.start();wall_start=perf_ns()
    try:
        while True:
            item=producer.next()
            if item is None:break
            f,raw,received=item;begin=perf_ns();fault=None;estimate=None;why='not_evaluated';rgb_ready=begin;active=False;ctx=None
            obs=f['relativeMs']
            try:
                rgb=decode(raw);rgb_ready=perf_ns();h,w=rgb.shape[:2]
                ctx=Context(frame=f['index'],goal_version=f['goalVersion'],observation_ms=obs,arrived_perf_ms=ms(received),width=w,height=h,authorized=f['goalAuthorized'],revoked=not f['goalAuthorized'])
                if geom is None:
                    why='no_verified_initial_point_geometry'
                elif f['index']==0:
                    if not valid_box(initial,rgb.shape):raise ValueError('Invalid shared point geometry')
                    policy=IdentityAnchorTracker(rgb,initial,obs,lease=lease) if method=='old_full_v3' else (ForegroundRoiTracker(rgb,geom,obs,lease=lease) if method=='roi_foreground' else RoiAnchorTracker(rgb,geom,obs,lease=lease))
                    guard=VirtualGuard(ctx.goal_version,initial,w,h);estimate=Estimate(tuple(map(float,initial)),1.,'shared_point_geometry_initial',1.,None,0);why='shared_sparse_point_geometry_initial'
                    if method=='roi_foreground' and policy.closed:estimate=None;why=policy.reason
                elif policy is None or guard is None:raise ValueError('Dropped first source before policy setup')
                elif not ctx.authorized or ctx.goal_version!=guard.version or not producer.current_authorized():
                    policy.withdraw('observable_goal_revocation');why='observable_goal_revocation'
                else:
                    active=not policy.closed
                    if method in ('roi_incremental','roi_foreground'):estimate,why=policy.update(rgb,obs,deadline_ns=received+100_000_000)
                    else:estimate,why=policy.update(rgb,obs)
                with producer.cv:
                    authorized_at_decision=producer.authorized_locked()
                    if not authorized_at_decision:
                        if policy:policy.withdraw('asynchronous_goal_revocation_before_candidate')
                        estimate=None;why='asynchronous_goal_revocation_before_candidate';decision=guard.hold(why,True) if guard else Decision(None,why,False)
                    elif guard:
                        proposal=Proposal(ctx.frame,ctx.goal_version,estimate) if estimate else None;decision=guard.evaluate(proposal,ctx,ms(perf_ns()))
                    else:decision=Decision(None,why,False)
                    end=perf_ns()
                    if decision.candidate is not None and not producer.authorized_locked():
                        policy.withdraw('goal_revoke_during_guard_commit');estimate=None;why='goal_revoke_during_guard_commit';decision=guard.hold(why,True);end=perf_ns();authorized_at_decision=False
                    elif decision.candidate is not None and end-received>100_000_000:
                        estimate=None;why='candidate_expired_during_guard_commit';decision=guard.hold(why);end=perf_ns()
            except Exception as e:
                fault=type(e).__name__;why='strategy_exception_'+fault
                if policy:policy.withdraw(why)
                decision=guard.hold(why,True) if guard else Decision(None,why,False);estimate=None;end=perf_ns();authorized_at_decision=producer.current_authorized()
            rows.append({'index':f['index'],'frameSha256':f['sha256'],'goalVersion':f['goalVersion'],'goalAuthorized':f['goalAuthorized'],'sourceRelativeMs':obs,'sourceEventSequence':f['eventSequence'],'distinctRGB':f['distinctRGB'],'checkpoint':f['index'] in ids,
                  'replayDeliveryRelativeMs':round(ms(received-producer.started_ns),6),'decisionRelativeMs':round(ms(end-producer.started_ns),6),'queueDelayMs':round(ms(begin-received),3),'decodeMs':round(ms(rgb_ready-begin),3),'availableRgbToDecisionMs':round(ms(end-rgb_ready),3),'receiptToDecisionMs':round(ms(end-received),3),
                  'activeTrackingAttempt':active,'estimate':asdict(estimate) if estimate else None,'policyReason':why,'guardReason':decision.reason,'leaseRevoked':decision.lease_revoked,'candidate':decision.candidate,'actualInputSent':False,'faultType':fault,'identityLeaseTrace':policy.trace() if policy else None,'authorizedAtDecision':authorized_at_decision})
    finally:producer.close()
    drops={x['index'] for x in producer.dropped};processed={x['index'] for x in rows};delivered={x['index'] for x in producer.records};assert processed.isdisjoint(drops) and processed|drops==delivered=={f['index'] for f in frames}
    return {'status':'completed','rows':rows,'deliveryRows':producer.records,'dropRows':producer.dropped,'revokeEvent':producer.revoke_event,'replayWallMs':round(ms(perf_ns()-wall_start),3),'plannedSourceFrames':len(frames),'processedDistinctRgbFrames':sum(r['distinctRGB'] for r in rows),'wallWindowMs':2400}

def run(label):
    if not label.isalnum():raise ValueError('Unique alphanumeric label')
    cv2.setNumThreads(1);m,a,pre=data06.load_tracking();root=data06.ROOT/'proof/anchor-lab/runs'/label;root.mkdir(parents=True,exist_ok=False)
    # Warm on synthetic fixtures; no formal future labels.
    rng=np.random.default_rng(22005);im=rng.integers(20,150,(675,960,3),dtype=np.uint8);cv2.circle(im,(300,350),25,(30,250,210),-1);g,_=propose(im,(300,350))
    if g:
        t=RoiAnchorTracker(im,g,0.);t.update(im,20.);v=IdentityAnchorTracker(im,g.box,0.);v.update(im,20.);u=ForegroundRoiTracker(im,g,0.);u.update(im,20.)
    obj={'schema':'foveafinch-paced-point-roi-v6','status':'in_progress','corpus':'06','artifactHashes':data06.HASHES,'methods':list(METHODS),'scope':'Same real full source packet stream, same point-conditioned shared initial geometry and lease, unchanged V3 vs unchanged ROI05 vs foreground-certified ROI06, separate identical virtual guard, no actual input, no future label or oracle bbox.','paramsIdentity':asdict(P3),'paramsROI':asdict(RP),'paramsForeground':asdict(FP),'paramsGeometry':asdict(GP),'actualGameInputs':0,'syntheticGuardFaults':fault_matrix(),'syntheticIdentityFaults':lease_fault_matrix(),'syntheticPacingFaults':pacing_fault_matrix(),'syntheticLocalFaults':local_fault_matrix(),'syntheticForegroundFaults':foreground_fault_matrix(),'opencvVersion':cv2.__version__,'clips':[]}
    start=perf_ns()
    for j,(c,init) in enumerate(zip(m['clips'],a['clips'])):
        packets={f['index']:data06.public_frame_path(f['path']).read_bytes() for f in c['frames']};geom=None;geom_reason='invalid_initial_point';gm=None
        if init['valid'] and packets:
            rgb=decode(packets[0]);t=perf_ns();geom,geom_reason=propose(rgb,init['initialPoint']);gm=round(ms(perf_ns()-t),3)
        order=METHODS[j%3:]+METHODS[:j%3];order=order if (j//3)%2==0 else order[::-1]
        r={'id':c['id'],'title':c['title'],'initialValid':init['valid'],'initialPoint':init.get('initialPoint'),'sharedGeometry':serialize(geom),'geometryReason':geom_reason,'geometryWallMs':gm,'initialLease':asdict(IdentityLease.from_initial(init)),'status':c['status'],'order':list(order),'arms':{}}
        for method in order:
            try:r['arms'][method]=run_arm(c,init,method,packets,geom)
            except Exception as e:r['arms'][method]={'status':'evaluation_exception','errorType':type(e).__name__,'rows':[],'dropRows':[],'deliveryRows':[]}
        obj['clips'].append(r);write(root/'progress.json',obj)
        print(c['id'],c['title'],'geometry',geom_reason,[(k,r['arms'][k]['status'],len(r['arms'][k]['rows']),len(r['arms'][k]['dropRows'])) for k in order],flush=True)
    obj.update(status='predictions_locked',totalWallSeconds=round((perf_ns()-start)/1e9,3));target=root/'predictions.json';write(target,obj)
    with (root/'LOCKED.json').open('x',encoding='utf8') as f:json.dump({'corpus':'06','predictionsSha256':data.digest(target),'artifactHashes':data06.HASHES,'futureLabelsOpened':False},f,indent=2)
    print('Predictions locked',data.digest(target),'actual inputs',obj['actualGameInputs'],flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--label',required=True);run(p.parse_args().label)
