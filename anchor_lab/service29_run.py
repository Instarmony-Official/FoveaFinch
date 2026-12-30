"""Phase29 actual old-source paced provisional geometry + semantic proof shadow."""
import argparse,os,math,hashlib
from pathlib import Path
import cv2
from .service28_run import resources,current_latest
from .event_data01 import ROOT,D,read,digest,write
from .run04 import PacedProducer,decode
from .roi06 import ForegroundRoiTracker
from .tracker03 import IdentityLease
from .tracker import Estimate
from .guard import Context,Proposal,Decision,VirtualGuard
from .event_track01 import Observation,now,ms
from .provisional29 import Frame
from .service29 import RawService,Coordinator
from .runtime27_profile import Sampler
PLAN=D/'service29b-dev-plan.json';PIN='95d656cc79007fb4b6c5d5e5ac316bddcbeb691b7d7b632e475c8ccaede2274e'
PROTO=ROOT/'anchor_lab/PROTOCOL_SERVICE29B.md'
def clip_run(c,init,packets,g,geom_why,geom_ms,epoch,coordinator,events,jobs,sampler,hz):
    frames=c['frames'];ids={z['frameIndex'] for z in c['checkpoints'] if z['frameIndex'] is not None}
    producer=PacedProducer(frames,packets,c['revokeAtMs'],ids);producer.start();coordinator.epoch_start(epoch,producer);lease=IdentityLease.from_initial(init);policy=None;guard=None;rows=[];prior=None;seen=set();tick=0;ticks=[i*1000/hz for i in range(int(frames[-1]['relativeMs']*hz/1000)+1)]
    def authorized_due(off):return c['revokeAtMs'] is None or off<c['revokeAtMs']
    try:
        while True:
            item=producer.next()
            if item is None:break
            sampler.check();
            if coordinator.error:raise RuntimeError('coordinator stopped: '+coordinator.error)
            f,raw,received=item;begin=now();rgb=decode(raw);decoded=now();obs=f['relativeMs'];auth=bool(f['goalAuthorized'] and producer.current_authorized());o=Observation(f['index'],obs,received,rgb,f['goalVersion'],auth);frame=Frame(o,f['sha256'],f['rgbSha256']);seen.add(f['rgbSha256'])
            ctx=Context(frame=o.index,goal_version=o.goal_version,observation_ms=obs,arrived_perf_ms=ms(received),width=960,height=675,authorized=auth,revoked=not auth)
            estimate=None;why='no_verified_initial_point_geometry';active_roi=False;roi_start=now();fault=None
            try:
                if g is not None and f['index']==0:
                    policy=ForegroundRoiTracker(rgb,g,obs,lease=lease);guard=VirtualGuard(ctx.goal_version,g.box,960,675)
                    if policy.closed:why=policy.reason
                    else:estimate=Estimate(tuple(map(float,g.box)),1.,'old_disclosed_point_geometry',1.,None,0);why='old_disclosed_initial_point_geometry'
                elif g is not None and policy is not None and guard is not None:
                    if not auth or f['goalVersion']!=guard.version:
                        policy.withdraw('actual_scope_revoke');why='actual_scope_revoke'
                    else:
                        active_roi=not policy.closed;estimate,why=policy.update(rgb,obs,deadline_ns=received+100_000_000)
                roi_end=now()
                with producer.cv:
                    allowed=producer.authorized_locked()
                    latest=bool(producer.records and producer.records[-1]['index']==o.index)
                    if not allowed or not auth:
                        if policy:policy.withdraw('actual_external_revoke_before_guard')
                        decision=guard.hold('actual_external_revoke_before_guard',True) if guard else Decision(None,'actual_external_revoke_before_guard',False)
                    elif not latest:
                        decision=guard.hold('actual_superseded_before_virtual_guard') if guard else Decision(None,'actual_superseded_before_virtual_guard',False)
                    else:
                        p=Proposal(o.index,o.goal_version,estimate) if estimate is not None else None
                        decision=guard.evaluate(p,ctx,ms(now())) if guard else Decision(None,why,False)
                    fast=now()
                    if decision.candidate is not None and (fast-received>100_000_000 or not producer.authorized_locked()):
                        decision=guard.hold('actual_deadline_or_revoke_before_virtual_commit',not producer.authorized_locked());fast=now()
            except Exception as e:
                fault=type(e).__name__;roi_end=now();fast=roi_end;allowed=producer.current_authorized();latest=False
                if policy:policy.withdraw('execution_fault')
                decision=guard.hold('execution_fault',True) if guard else Decision(None,'execution_fault',False)
            rows.append({'index':o.index,'frameSha256':f['sha256'],'distinctRGB':f['distinctRGB'],'goalVersion':o.goal_version,'goalAuthorized':f['goalAuthorized'],'actualSourceReceiptNs':received,'actualSourceRelativeMs':obs,'roiStartNs':roi_start,'roiEndNs':roi_end,'fastDoneNs':fast,'actualQueueMs':ms(begin-received),'actualDecodeMs':ms(decoded-begin),'actualActiveRoiComputeMs':ms(roi_end-roi_start),'actualReceiptToFastMs':ms(fast-received),'activeTrackingAttempt':active_roi,'roiReason':why,'guardReason':decision.reason,'latestAtVirtualCheck':latest,'authorizedAtDecision':allowed,'candidate':decision.candidate,'trace':policy.trace() if policy else None,'faultType':fault,'actualInputSent':False})
            coordinator.observe(epoch,frame)
            # Every due tick accounted. The newest available current source
            # is eligible only if original actual source/goal is still fresh.
            due=[]
            while tick<len(ticks) and ticks[tick]<=obs+1e-7:
                due.append((tick,ticks[tick]));tick+=1
            for j,(ti,off) in enumerate(due):
                dd={'epoch':epoch,'clipId':c['id'],'tick':ti,'dueOffsetMs':off,'dueNs':producer.started_ns+round(off*1e6),'eligible':authorized_due(off),'sourceIndex':o.index}
                events.append(dd)
                if not dd['eligible']:dd['disposition']='scheduled_after_revoke_hold';continue
                if j<len(due)-1:dd['disposition']='superseded_due_tick';continue
                if not auth or not producer.current_authorized():dd['disposition']='revoke_before_eligible_event_submission';continue
                if now()-dd['dueNs']>100_000_000 or now()-received>100_000_000:dd['disposition']='already_expired_due_or_current';continue
                if not current_latest(producer,o):dd['disposition']='source_superseded_at_submission';continue
                if coordinator.is_busy():dd['disposition']='single_inflight_busy_drop';continue
                k=len(jobs)+1
                job={'jobId':k,'epoch':epoch,'clipId':c['id'],'title':c['title'],'sourceIndex':o.index,'sourceSha256':f['sha256'],'sourceRgbSha256':f['rgbSha256'],'sourceReceiptNs':received,'sourceRelativeMs':obs,'dueNs':dd['dueNs'],'goalVersion':o.goal_version,'submittedNs':now()}
                if coordinator.submit(job,raw,frame,prior):jobs.append(job);dd['disposition']='actual_submitted';dd['jobId']=k
                else:dd['disposition']='queue_full_hold'
            prior=frame
        # preserve due opportunities even when no last fresh received packet
        for ti in range(tick,len(ticks)):
            off=ticks[ti];events.append({'epoch':epoch,'clipId':c['id'],'tick':ti,'dueOffsetMs':off,'dueNs':producer.started_ns+round(off*1e6),'eligible':authorized_due(off),'sourceIndex':None,'disposition':'source_ended_before_scheduled_tick' if authorized_due(off) else 'scheduled_after_revoke_hold'})
    finally:
        coordinator.epoch_end(epoch);producer.close()
    drops={x['index'] for x in producer.dropped};processed={x['index'] for x in rows};delivered={x['index'] for x in producer.records}
    exact=processed.isdisjoint(drops) and processed|drops==delivered=={f['index'] for f in frames}
    return {'epoch':epoch,'clipId':c['id'],'title':c['title'],'actualReplayStartedNs':producer.started_ns,'actualSourceEndNs':now(),'originalSourceSpanMs':frames[-1]['relativeMs'],'authorizedSourceSpanMs':min(frames[-1]['relativeMs'],c['revokeAtMs']) if c['revokeAtMs'] is not None else frames[-1]['relativeMs'],'expectedSourcePackets':len(frames),'actualProcessedDistinct':len(seen),'exactSourceAccounting':exact,'initialGeometryReason':geom_why,'initialGeometryPreparationMs':geom_ms,'rows':rows,'deliveryRows':producer.records,'dropRows':producer.dropped,'revokeEvent':producer.revoke_event}
def run(spec,outdir):
    assert digest(PLAN)==PIN;plan=read(PLAN);outdir=Path(outdir);outdir.mkdir(exist_ok=False,parents=True);cv2.setNumThreads(1)
    os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
    rs,prep_ms=resources(plan,spec);sampler=Sampler();service=None;coord=None;results=[];events=[];jobs=[];error=None;st=now();completed=False;stopped=False;coord_stopped=False
    try:
        service=RawService(plan['warmSamples'],spec['torchThreads']);coord=Coordinator(service)
        for epoch,(c,init,packets,g,why,gm) in enumerate(rs):
            results.append(clip_run(c,init,packets,g,why,gm,epoch,coord,events,jobs,sampler,spec['offeredHz']))
        completed=len(results)==len(rs)
    except Exception as e:error=type(e).__name__;print(spec['runId'],'stopped',error,str(e)[:120],flush=True)
    finally:
        if coord:coord_stopped=bool(coord.close());error=error or coord.error
        if service:stopped=service.stop()
        sampler.close()
    for r in results:
        js=[j for j in jobs if j.get('reply') and j['reply'].get('forwardStartedNs') is not None]
        for z in r['rows']:
            z['actualActiveRoiForwardOverlap']=bool(z['activeTrackingAttempt'] and any(j['reply']['forwardStartedNs']<z['roiEndNs'] and j['reply']['forwardFinishedNs']>z['roiStartNs'] for j in js))
    obj={'schema':'foveafinch-service29-actual-paced-speculative-dev-v1','planSha256':PIN,'protocolSha256':digest(PROTO),'spec':spec,'status':'completed' if completed and stopped and coord_stopped and not error else 'incomplete','errorType':error,'workerStopped':stopped,'provisionalCoordinatorStopped':coord_stopped,'sourcePreparationMs':prep_ms,'actualStartupMs':ms(service.hostReadyNs-service.launchNs) if service else None,'actualWorkerStartup':service.ready if service else None,'actualWallIncludingStartupMs':ms(now()-st),'epochs':results,'events':events,'jobs':jobs,'resource':sampler.summary(),'priorTruthOpened':False,'semanticProofAuthorization':False,'actualNativeInputs':0,'actualModelApiCalls':0,'preSemanticGeometryOnly':True}
    f=outdir/'run.json';write(f,obj);print('LOCKED PHASE29',spec['runId'],digest(f),'status',obj['status'],'epochs',len(results),'jobs',len(jobs),'timely dispositions',sum(j.get('disposition') in ('current_validated_hold','current_verified_proofs') for j in jobs),'technical current proofs',sum(len(j.get('actualCurrentProofs',[])) for j in jobs),flush=True);return obj
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run-id',required=True);p.add_argument('--outdir',required=True);a=p.parse_args();spec=next(z for z in read(PLAN)['runs'] if z['runId']==a.run_id);run(spec,a.outdir)
