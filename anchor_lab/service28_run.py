"""Actual paced old-source ROI + persistent semantic service, no native input."""
import argparse,json,hashlib,queue,threading,multiprocessing,math,time,os
from pathlib import Path
from collections import deque
import cv2,numpy as np
from .event_data01 import ROOT,D,read,digest,write
from .data06 import load_bytes,public_frame_path
from .run04 import PacedProducer,decode
from .roi06 import ForegroundRoiTracker
from .geometry05 import propose
from .tracker03 import IdentityLease
from .tracker import Estimate
from .guard import Context,Proposal,Decision,VirtualGuard
from .event_track01 import Observation,bind_candidate,now,ms
from .event_discovery01 import EP
from .service28_worker import worker_main
from .runtime27_profile import Sampler
PLAN=D/'service28-dev-plan.json';PIN='e7a984aa08fcfc978b774b3aaa594ee3ecda0169c0d7d10671811f8ca3ef96ed'
PROTO=ROOT/'anchor_lab/PROTOCOL_SERVICE28.md'
def resources(plan,spec):
    m=load_bytes('manifest');a=load_bytes('initial');ci={c['id']:c for c in m['clips']};ai={p['id']:p for p in a['clips']};out=[];ts=now()
    for key in spec['clipOrder']:
        c=ci[key];init=ai[key];packets={}
        for f in c['frames']:
            b=public_frame_path(f['path']).read_bytes();assert hashlib.sha256(b).hexdigest()==f['sha256'];packets[f['index']]=b
        x=decode(packets[0]);st=now();g,why=propose(x,init['initialPoint']);out.append((c,init,packets,g,why,ms(now()-st)))
    return out,ms(now()-ts)
class Service:
    def __init__(self,spec,warm):
        self.mode=spec['transport'];self.threads=spec['torchThreads'];self.proc=None;self.th=None
        if self.mode=='process':
            ctx=multiprocessing.get_context('spawn');self.req=ctx.Queue(maxsize=1);self.res=ctx.Queue(maxsize=1)
            self.proc=ctx.Process(target=worker_main,args=(self.req,self.res,self.threads,warm),daemon=True)
        else:
            self.req=queue.Queue(maxsize=1);self.res=queue.Queue(maxsize=1);self.th=threading.Thread(target=worker_main,args=(self.req,self.res,self.threads,warm),daemon=True)
        self.launchNs=now();(self.proc or self.th).start()
        self.ready=self.res.get(timeout=100);self.hostReadyNs=now()
        if self.ready.get('kind')!='ready':raise RuntimeError('Worker did not initialize: '+str(self.ready.get('errorType')))
        assert self.ready['threads']==self.threads and self.launchNs<=self.ready['workerStartedNs']<=self.ready['workerReadyNs']<=self.hostReadyNs
    def get(self):
        try:return self.res.get_nowait()
        except queue.Empty:return None
    def submit(self,q):self.req.put_nowait(q)
    def stop(self):
        try:self.req.put(None,timeout=5)
        except queue.Full:pass
        if self.proc:
            self.proc.join(20)
            if self.proc.is_alive():self.proc.terminate();self.proc.join(5);return False
            self.req.close();self.res.close();return self.proc.exitcode==0
        self.th.join(25);return not self.th.is_alive()
def current_latest(producer,o):
    with producer.cv:
        return producer.authorized_locked() and bool(producer.records) and producer.records[-1]['index']==o.index
def finish_job(j,reason,actual=None,end_ns=None):
    j['disposition']=reason;j['validatedNs']=now() if end_ns is None else end_ns;j['actualOriginToValidationMs']=ms(j['validatedNs']-j['sourceReceiptNs']);j['actualDueToValidationMs']=ms(j['validatedNs']-j['dueNs'])
    j['actualCurrentProofs']=actual or []
def poll_result(service,active,epoch):
    if active is None or active.get('reply') is not None:return
    q=service.get()
    if q is None:return
    active['replyReceivedNs']=now();active['reply']=q
    if q.get('kind')!='result' or q.get('jobId')!=active['jobId']:
        finish_job(active,'worker_protocol_mismatch');return
    if q.get('errorType'):finish_job(active,'worker_error_'+q['errorType']);return
    assert q['workerReceivedNs']>=active['submittedNs'] and q['workerReadyToReturnNs']>=q['workerReceivedNs'] and active['replyReceivedNs']>=q['workerReadyToReturnNs']
    active['actualQueueAndInputTransportMs']=ms(q['workerReceivedNs']-active['submittedNs'])
    active['actualReturnTransportAndPollMs']=ms(active['replyReceivedNs']-q['workerReadyToReturnNs'])
    active['actualOriginToReplyMs']=ms(active['replyReceivedNs']-active['sourceReceiptNs'])
    if active['epoch']!=epoch:finish_job(active,'prior_epoch_result_discarded')
def verify_ready(active,o,epoch,history,producer):
    if active is None or 'disposition' in active or not active.get('reply'):return
    q=active['reply'];start=now()
    if active['epoch']!=epoch or q['epoch']!=epoch:finish_job(active,'wrong_epoch');return
    if active['goalVersion']!=o.goal_version or q['goalVersion']!=o.goal_version or not o.authorized or not producer.current_authorized():finish_job(active,'external_revoke_or_wrong_version');return
    if q['sourceSha256']!=active['sourceSha256'] or q['rawSourceSha256Verified']!=active['sourceSha256']:finish_job(active,'wrong_source_hash');return
    if not 0<=start-active['sourceReceiptNs']<=100_000_000:finish_job(active,'origin_semantic_ttl_expired');return
    if not current_latest(producer,o):return
    src=next((x for x in history if x.index==active['sourceIndex']),None)
    if src is None:finish_job(active,'origin_history_missing');return
    proofs=[];denied=[]
    for row in q['sourceGeometryCandidates']:
        if now()-active['sourceReceiptNs']>100_000_000:denied.append({'candidateId':row['candidateId'],'reason':'origin_ttl_during_candidate_proof'});continue
        t,why=bind_candidate(row,row['score'],row['threshold'],active['jobId'],src,o,list(history),row['candidateId']+1)
        if t is None:denied.append({'candidateId':row['candidateId'],'reason':why});continue
        proofs.append({'candidateId':row['candidateId'],'originIndex':t.origin_index,'currentIndex':t.current_index,'box':list(t.estimate.box),'identityTrace':t.tracker.trace(),'proofAtNs':now(),'actualInputSent':False})
    active['actualValidationMs']=ms(now()-start);active['proofDenials']=denied;active['validatedAgainstCurrentIndex']=o.index;active['validatedAgainstCurrentReceiptNs']=o.receipt_ns
    # Atomically validate against the independently wall-paced latest source
    # and revoke. A proof can exist internally but not survive current scope.
    with producer.cv:
        done=now()
        if not producer.authorized_locked() or not o.authorized or active['goalVersion']!=o.goal_version:reason='revoke_during_current_proof';proofs=[]
        elif not producer.records or producer.records[-1]['index']!=o.index:reason='superseded_during_current_proof';proofs=[]
        elif done-active['sourceReceiptNs']>100_000_000 or done-o.receipt_ns>100_000_000:reason='ttl_during_current_proof';proofs=[]
        else:reason='current_verified_proofs' if proofs else 'current_validated_hold'
        finish_job(active,reason,proofs,done)
        # No virtual or native action even for proven geometry.
        active['proofsNeverActionAuthorization']=True;active['actualInputSent']=False
def clip_run(c,init,packets,g,geom_why,geom_ms,epoch,service,active,events,jobs,sampler,hz):
    frames=c['frames'];ids={z['frameIndex'] for z in c['checkpoints'] if z['frameIndex'] is not None}
    producer=PacedProducer(frames,packets,c['revokeAtMs'],ids);producer.start();lease=IdentityLease.from_initial(init);policy=None;guard=None;rows=[];history=deque(maxlen=EP.source_history_max_frames);seen=set();tick=0;ticks=[i*1000/hz for i in range(int(frames[-1]['relativeMs']*hz/1000)+1)]
    def authorized_due(off):return c['revokeAtMs'] is None or off<c['revokeAtMs']
    try:
        while True:
            item=producer.next()
            if item is None:break
            sampler.check();f,raw,received=item;begin=now();rgb=decode(raw);decoded=now();obs=f['relativeMs'];auth=bool(f['goalAuthorized'] and producer.current_authorized());o=Observation(f['index'],obs,received,rgb,f['goalVersion'],auth);history.append(o);seen.add(f['rgbSha256'])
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
            poll_result(service,active,epoch)
            verify_ready(active,o,epoch,history,producer)
            if active and 'disposition' in active:active=None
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
                if active is not None:dd['disposition']='single_inflight_busy_drop';continue
                k=len(jobs)+1
                job={'jobId':k,'epoch':epoch,'clipId':c['id'],'title':c['title'],'sourceIndex':o.index,'sourceSha256':f['sha256'],'sourceRgbSha256':f['rgbSha256'],'sourceReceiptNs':received,'sourceRelativeMs':obs,'dueNs':dd['dueNs'],'goalVersion':o.goal_version,'submittedNs':now()}
                try:
                    service.submit(job|{'raw':raw});job['submitReturnedNs']=now();jobs.append(job);active=job;dd['disposition']='actual_submitted';dd['jobId']=k
                except queue.Full:dd['disposition']='queue_full_hold'
        # preserve due opportunities even when no last fresh received packet
        for ti in range(tick,len(ticks)):
            off=ticks[ti];events.append({'epoch':epoch,'clipId':c['id'],'tick':ti,'dueOffsetMs':off,'dueNs':producer.started_ns+round(off*1e6),'eligible':authorized_due(off),'sourceIndex':None,'disposition':'source_ended_before_scheduled_tick' if authorized_due(off) else 'scheduled_after_revoke_hold'})
        poll_result(service,active,epoch)
        if active and active.get('reply') and 'disposition' not in active:finish_job(active,'source_window_ended_before_validation')
        if active and 'disposition' in active:active=None
    finally:producer.close()
    drops={x['index'] for x in producer.dropped};processed={x['index'] for x in rows};delivered={x['index'] for x in producer.records}
    exact=processed.isdisjoint(drops) and processed|drops==delivered=={f['index'] for f in frames}
    return {'epoch':epoch,'clipId':c['id'],'title':c['title'],'actualReplayStartedNs':producer.started_ns,'actualSourceEndNs':now(),'originalSourceSpanMs':frames[-1]['relativeMs'],'authorizedSourceSpanMs':min(frames[-1]['relativeMs'],c['revokeAtMs']) if c['revokeAtMs'] is not None else frames[-1]['relativeMs'],'expectedSourcePackets':len(frames),'actualProcessedDistinct':len(seen),'exactSourceAccounting':exact,'initialGeometryReason':geom_why,'initialGeometryPreparationMs':geom_ms,'rows':rows,'deliveryRows':producer.records,'dropRows':producer.dropped,'revokeEvent':producer.revoke_event},active
def run(spec,outdir,verify=True):
    assert digest(PLAN)==PIN;plan=read(PLAN);outdir=Path(outdir);outdir.mkdir(exist_ok=False,parents=True)
    cv2.setNumThreads(1);rs,prep_ms=resources(plan,spec);sampler=Sampler();service=None;results=[];events=[];jobs=[];active=None;error=None;st=now();completed=False;stopped=False
    try:
        service=Service(spec,plan['warmSamples']);start=now()
        for epoch,(c,init,packets,g,why,gm) in enumerate(rs):
            x,active=clip_run(c,init,packets,g,why,gm,epoch,service,active,events,jobs,sampler,spec['offeredHz']);results.append(x)
            # Current verified ROI events are independent from semantic proof;
            # no sleep, artificial pause or model reset between source clips.
        last=now()
        if active:
            for _ in range(100):
                poll_result(service,active,-1)
                if active.get('reply') or 'disposition' in active:break
                time.sleep(.02)
            if 'disposition' not in active:finish_job(active,'run_source_ended_before_worker_reply')
        completed=len(results)==len(rs)
    except Exception as e:
        error=type(e).__name__;print(spec['runId'],'stopped',error,str(e)[:180],flush=True)
    finally:
        if service:stopped=service.stop()
        sampler.close()
    for r in results:
        # actual ROI interval overlap with worker synchronized forward, not
        # merely pending/not done. Timestamps share Windows perf counter.
        jobs_here=[j for j in jobs if j.get('reply') and j['reply'].get('forwardStartedNs') is not None]
        for z in r['rows']:
            z['actualActiveRoiForwardOverlap']=bool(z['activeTrackingAttempt'] and any(j['reply']['forwardStartedNs']<z['roiEndNs'] and j['reply']['forwardFinishedNs']>z['roiStartNs'] for j in jobs_here))
    obj={'schema':'foveafinch-service28-actual-paced-disclosed-diagnostic-v1','planSha256':PIN,'protocolSha256':digest(PROTO),'spec':spec,'status':'completed' if completed and stopped and not error else 'incomplete','errorType':error,'workerStopped':stopped,'sourcePreparationMs':prep_ms,'actualStartupMs':ms(service.hostReadyNs-service.launchNs) if service else None,'actualWorkerStartup':service.ready if service else None,'actualWallIncludingStartupMs':ms(now()-st),'epochs':results,'events':events,'jobs':jobs,'resource':sampler.summary(),'priorTruthOpened':False,'semanticProofAuthorization':False,'actualNativeInputs':0,'actualModelApiCalls':0}
    dest=outdir/'run.json';write(dest,obj);print('LOCKED SERVICE RUN',spec['runId'],digest(dest),'status',obj['status'],'epochs',len(results),'jobs',len(jobs),flush=True)
    return obj
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--run-id',required=True);p.add_argument('--outdir',required=True);a=p.parse_args()
    plan=read(PLAN);spec=next(z for z in plan['runs'] if z['runId']==a.run_id)
    run(spec,a.outdir)
